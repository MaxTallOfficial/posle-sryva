// Значки 2.0: убрать светло-серый фон картинки с сайта ассетов (art/concept/tripo/<id>/concept.png), смягчить кромку, вписать в квадрат.
// swiftc -O matte.swift -o matte && ./matte concept.png out.png 256
import AppKit
// matte <in.png> <out.png> <size>: убрать светло-серый фон заливкой от краёв, смягчить кромку, уменьшить
let a = CommandLine.arguments
let img = NSImage(contentsOfFile: a[1])!
var r = NSRect(origin: .zero, size: img.size)
let cg = img.cgImage(forProposedRect: &r, context: nil, hints: nil)!
let w = cg.width, h = cg.height
var b = [UInt8](repeating: 0, count: w*h*4)
let cs = CGColorSpaceCreateDeviceRGB()
let ctx = CGContext(data: &b, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
@inline(__always) func px(_ p: Int) -> (Int, Int, Int) { let i = p*4; return (Int(b[i]), Int(b[i+1]), Int(b[i+2])) }
func bgLike(_ c: (Int,Int,Int)) -> Bool { let mx = max(c.0,c.1,c.2), mn = min(c.0,c.1,c.2); return mx - mn < 16 && mx > 150 }
var bg = [Bool](repeating: false, count: w*h)
var q = [Int](); q.reserveCapacity(w*h/2)
for x in 0..<w { q.append(x); q.append((h-1)*w + x) }
for y in 0..<h { q.append(y*w); q.append(y*w + w - 1) }
var seen = [Bool](repeating: false, count: w*h)
for p in q { seen[p] = true }
var head = 0
while head < q.count {
  let p = q[head]; head += 1
  let c = px(p)
  if !bgLike(c) { continue }
  bg[p] = true
  let x = p % w, y = p / w
  for n in [x > 0 ? p-1 : -1, x < w-1 ? p+1 : -1, y > 0 ? p-w : -1, y < h-1 ? p+w : -1] where n >= 0 && !seen[n] {
    let d = px(n); if abs(d.0-c.0) + abs(d.1-c.1) + abs(d.2-c.2) < 14 { seen[n] = true; q.append(n) }
  }
}
// кромка: пиксели объекта рядом с фоном — альфа по отличию от фона, цвет очищаем от серого
var out = [UInt8](repeating: 0, count: w*h*4)
for p in 0..<(w*h) {
  let i = p*4
  if bg[p] { continue }
  let x = p % w, y = p / w
  var nb: (Int,Int,Int)? = nil
  for n in [x > 0 ? p-1 : -1, x < w-1 ? p+1 : -1, y > 0 ? p-w : -1, y < h-1 ? p+w : -1] where n >= 0 && bg[n] { nb = px(n); break }
  var c = px(p); var al = 255.0
  if let g = nb {
    let dist = Double(abs(c.0-g.0) + abs(c.1-g.1) + abs(c.2-g.2))
    let t = min(1.0, max(0.15, dist / 90.0)); al = 255 * t
    func un(_ v: Int, _ gv: Int) -> Int { Int(max(0, min(255, (Double(v) - Double(gv) * (1 - t)) / t))) }
    c = (un(c.0, g.0), un(c.1, g.1), un(c.2, g.2))
  }
  let f = al / 255
  out[i] = UInt8(Double(c.0) * f); out[i+1] = UInt8(Double(c.1) * f); out[i+2] = UInt8(Double(c.2) * f); out[i+3] = UInt8(al)
}
// обрезать по содержимому с полем и вписать в квадрат
var minX = w, minY = h, maxX = 0, maxY = 0
for y in 0..<h { for x in 0..<w where out[(y*w+x)*4+3] > 20 { minX = min(minX,x); maxX = max(maxX,x); minY = min(minY,y); maxY = max(maxY,y) } }
let full = CGContext(data: &out, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
let side = max(maxX-minX, maxY-minY), pad = side / 14
let S = Int(a[3])!
let dst = CGContext(data: nil, width: S, height: S, bitsPerComponent: 8, bytesPerRow: S*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
dst.interpolationQuality = .high
let k = Double(S) / Double(side + 2*pad)
// CG: начало координат внизу
let ox = Double(pad - minX + (side - (maxX-minX))/2) * k
let oyTop = Double(pad - minY + (side - (maxY-minY))/2) * k
dst.draw(full, in: CGRect(x: ox, y: Double(S) - oyTop - Double(h)*k, width: Double(w)*k, height: Double(h)*k))
let rep = NSBitmapImageRep(cgImage: dst.makeImage()!)
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2]))
