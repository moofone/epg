import Foundation
extension Foundation.Bundle {
    static let module: Bundle = {
        let path = ProcessInfo.processInfo.environment["EXHAUST_RESOURCES"] ?? (URL(fileURLWithPath: CommandLine.arguments[0]).deletingLastPathComponent().appendingPathComponent("res.bundle").path)
        guard let b = Bundle(path: path) else { fatalError("resource bundle missing at \(path)") }
        return b
    }()
}
