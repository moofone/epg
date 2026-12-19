// replay <rows.json> <guide.json> <out-prefix>; rows: [[id, name, [groups]]]; guide: {"names":{sid:[..]},"icons":{sid:url}}
import Foundation
@testable import FeatureLiveTVCore
import CoreModels

@main struct Replay {
    static func main() throws {
        let a = CommandLine.arguments
        let rowsRaw = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: a[1]))) as! [[Any]]
        let guide = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: a[2]))) as! [String: Any]
        let names = guide["names"] as! [String: [String]]
        let icons = (guide["icons"] as! [String: String]).compactMapValues { URL(string: $0) }
        var loopGroups: [String: Bool] = [:]
        var splitter = IPTVChannelName.BatchSplitter()
        var rows: [LiveTVPrototypeChannel] = []
        for (n, r) in rowsRaw.enumerated() {
            let id = r[0] as! String, raw = r[1] as! String, groups = r[2] as? [String] ?? []
            let slot = LiveTVEventSlotClassifier.classify(name: raw, groups: groups)
            if let slot, LiveTVPlaceholder.isPlaceholder(slot, now: Date()) { continue }
            let loop = slot == nil ? LiveTVChannelKind.catalogLoopTitle(name: raw, groups: groups, loopGroups: &loopGroups) : nil
            let split = splitter.split(raw, groups: groups)
            let base = LiveTVPrototypeChannel(id: id, number: n + 1, name: raw, category: groups.first ?? "", symbol: "tv", accent: 0, source: .iptv, tagline: "", groups: groups)
            if base.isSectionMarker { continue }
            rows.append(LiveTVPrototypeChannel(
                id: id, number: n + 1, name: split.name, category: groups.first ?? "", symbol: "tv", accent: 0,
                source: .iptv, tagline: "",
                language: split.tags.lazy.compactMap(\.language).first,
                country: split.tags.lazy.compactMap(\.country).first,
                groups: groups, tags: split.tags, eventSlot: slot, loopTitle: loop))
        }
        let matcher = LiveTVGuideMatcher()
        let result = try matcher.channelIcons(channels: rows, names: names, icons: icons, trustsGuideIDs: false)
        try JSONSerialization.data(withJSONObject: result.mapValues(\.absoluteString), options: [.sortedKeys]).write(to: URL(fileURLWithPath: a[3] + "-icons.json"))
        print("REPLAY rows=\(rows.count) icons=\(result.count)")
    }
}
