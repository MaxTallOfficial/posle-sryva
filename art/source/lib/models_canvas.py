import os, json, shutil, datetime, math
SRC='/Users/maxtall/Farm/art/export/icons'
ROOT=os.environ.get('CANVAS_ROOT', '/private/tmp/claude-501/s/218699006980/scratchpad/canvas')
P=ROOT+'/project'
os.makedirs(P+'/icons',exist_ok=True)
names=sorted(f[:-4] for f in os.listdir(SRC) if f.endswith('.png') and not f.endswith('_128.png'))
for n in names: shutil.copy(f'{SRC}/{n}.png',f'{P}/icons/{n}.png')
BUILD=('workbench','sawmill','stonecutter','assembly_rig','smelter','loom','ammo_press','forge','kitchen','terminal','storage','campfire','bed','yard_pole','construction','sewing_table','coal_pit','oil_press','medbay','pier','worker_post','chemlab','supply_box','garage','ore_incubator','mine_headframe')
def cat(n):
    if n.startswith(BUILD): return 'build'
    if n.startswith(('deadwood','fence_old','pallets','mower')): return 'world'
    if n.startswith('tool_') or n.startswith('bobber') or n=='toolbox_old': return 'tools'
    if n.startswith(('wpn_','gun_','ammo_','thr_')): return 'weapons'
    if n.startswith(('med_','food_')): return 'medfood'
    if n.startswith('res_'): return 'res'
    if n.startswith('veh_'): return 'veh'
    return 'finds'
CATS=[('build','Постройки и станки'),('tools','Инструменты'),('weapons','Оружие, патроны, гранаты'),('medfood','Лекарства и еда'),('res','Ресурсы'),('finds','Находки и расходники'),('veh','Транспорт'),('world','Точки добычи и косилка')]
groups={k:[n for n in names if cat(n)==k] for k,_ in CATS}
COLS=8; TILE=150; GAP=12; PAD=32; HEAD=72
W=PAD*2+COLS*TILE+(COLS-1)*GAP
boards={}; order=[]; y=0; x=0
for k,title in CATS:
    items=groups[k]
    if not items: continue
    rows=math.ceil(len(items)/COLS)
    H=PAD*2+HEAD+rows*(TILE+28)+(rows-1)*GAP
    fn=('Main' if k=='build' else k.capitalize())+'.dc.html'
    tiles='\n'.join(f'<figure style="margin: 0; display: flex; flex-direction: column; align-items: center; gap: 6px"><div style="width: {TILE}px; height: {TILE}px; border-radius: 10px; background: #e9e6dc; display: flex; align-items: center; justify-content: center"><img src="icons/{n}.png" alt="{n}" style="width: {TILE-14}px; height: {TILE-14}px; object-fit: contain"></div><figcaption style="font-size: 12px; color: #4a463e; font-family: ui-monospace, Menlo, monospace">{n}</figcaption></figure>' for n in items)
    html=f'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0}}
</style>
</helmet>
<div style="width: {W}px; min-height: {H}px; box-sizing: border-box; padding: {PAD}px; background: #f6f4ee; font-family: Rubik, system-ui, sans-serif; color: #1f1d19">
<div style="display: flex; align-items: baseline; gap: 14px; height: {HEAD}px">
<h1 style="margin: 0; font-size: 32px; font-weight: 600">{title}</h1>
<p style="margin: 0; font-size: 15px; color: #5c574d">{len(items)}</p>
</div>
<div style="display: grid; grid-template-columns: repeat({COLS}, minmax(0, 1fr)); gap: {GAP}px">
{tiles}
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{W},"height":{H}}}}}'>
class Component extends DCLogic {{
renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>'''
    open(f'{P}/{fn}','w').write(html)
    boards[fn]={'x':x,'y':y,'w':W,'h':H,'title':title}; order.append(fn)
    y+=H+120
idx={'v':3,'createdOnFiles':{'v':1,'at':datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')},'title':'После Срыва — модели','launch':{'view':'canvas'},'pages':[],'boards':boards,'order':order,'notes':{},'designSystems':[]}
json.dump(idx,open(f'{P}/canvas.json','w'),ensure_ascii=False,indent=1)
print({k:len(v) for k,v in groups.items()}, order)
