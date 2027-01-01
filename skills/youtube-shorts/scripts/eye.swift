// 폴더 안 jpg마다 얼굴을 찾아 "파일 눈뜬정도 시선치우침 고개돌림"을 출력한다. 얼굴이 없으면 0 9 9.
import Vision
import AppKit
let d = CommandLine.arguments[1]
func box(_ e: VNFaceLandmarkRegion2D, _ s: CGSize) -> CGRect {
  let p = e.pointsInImage(imageSize: s)
  let x: [CGFloat] = p.map { $0.x }
  let y: [CGFloat] = p.map { $0.y }
  return CGRect(x: x.min()!, y: y.min()!, width: max(x.max()! - x.min()!, 1), height: y.max()! - y.min()!)
}
let files = try! FileManager.default.contentsOfDirectory(atPath: d).sorted().filter { $0.hasSuffix(".jpg") }
for f in files {
  guard let ns = NSImage(contentsOfFile: d + "/" + f), let im = ns.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
  let r = VNDetectFaceLandmarksRequest()
  try? VNImageRequestHandler(cgImage: im).perform([r])
  let faces = (r.results ?? []).sorted { $0.boundingBox.width > $1.boundingBox.width }
  let s = CGSize(width: im.width, height: im.height)
  guard let o = faces.first, let l = o.landmarks, let a = l.leftEye, let b = l.rightEye else { print(f, 0, 9, 9); continue }
  let p = box(a, s), q = box(b, s)
  let open = min(Double(p.height / p.width), Double(q.height / q.width))
  var gaze = 0.0
  if let i = l.leftPupil, let j = l.rightPupil {
    let u = i.pointsInImage(imageSize: s)[0], v = j.pointsInImage(imageSize: s)[0]
    gaze = Double((u.x - p.midX) / p.width + (v.x - q.midX) / q.width) / 2
  }
  print(f, String(format: "%.3f %.3f %.3f", open, gaze, o.yaw?.doubleValue ?? 0))
}
