import Foundation
import Speech
import AVFoundation
@main struct T {
  static func main() async throws {
    let ja = Locale(identifier: "ja-JP")
    let inst = await SpeechTranscriber.installedLocales.map{ $0.identifier(.bcp47) }
    guard inst.contains("ja-JP") else { print("日本語の部品が未導入"); return }
    let tr = SpeechTranscriber(locale: ja, preset: .transcription)
    let an = SpeechAnalyzer(modules: [tr])
    let f = try AVAudioFile(forReading: URL(fileURLWithPath: CommandLine.arguments[1]))
    let r = Task { var s = ""; for try await x in tr.results { let c = Int(x.range.start.seconds); s += String(format: "[%02d:%02d:%02d] ", c/3600, c%3600/60, c%60) + String(x.text.characters) + "\n" }; return s }

    if let last = try await an.analyzeSequence(from: f) { try await an.finalizeAndFinish(through: last) } else { await an.cancelAndFinishNow() }
    print(try await r.value)
  }
}
