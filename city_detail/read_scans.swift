// Reads page images with Apple's on-device Vision text recognition.
// Usage: vocr image.png ...   Output: file, x0, y0, x1, y1 (0-1, top left origin), confidence, text
import Foundation
import Vision
import ImageIO

for path in CommandLine.arguments.dropFirst() {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
        FileHandle.standardError.write("cannot read \(path)\n".data(using: .utf8)!)
        continue
    }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    req.minimumTextHeight = 0.004
    try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
    for o in req.results ?? [] {
        guard let c = o.topCandidates(1).first else { continue }
        let b = o.boundingBox
        print([URL(fileURLWithPath: path).lastPathComponent,
               String(format: "%.4f", b.minX), String(format: "%.4f", 1 - b.maxY),
               String(format: "%.4f", b.maxX), String(format: "%.4f", 1 - b.minY),
               String(format: "%.2f", c.confidence),
               c.string.replacingOccurrences(of: "\t", with: " ")].joined(separator: "\t"))
    }
}
