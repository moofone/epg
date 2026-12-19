#!/bin/bash
set -e
cd "$(dirname "$0")"
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
B=mod; mkdir -p $B
SDK=$(xcrun --sdk macosx --show-sdk-path)
sw() { m=$1; shift; xcrun swiftc -sdk $SDK -target arm64-apple-macos15.0 -O -wmo -parse-as-library -package-name plozz -swift-version 5 -enable-testing -I $B -module-name $m -emit-module -emit-module-path $B/$m.swiftmodule -emit-library -static -o $B/lib$m.a "$@" 2>&1 | grep -E "error:" | head -10; test -f $B/lib$m.a; }
for m in CoreModels CoreNetworking MetadataKit; do [ -f $B/lib$m.a ] || sw $m $(find Sources/$m -name '*.swift'); done
sw FeatureLiveTVCore $(find Sources/FeatureLiveTVCore -name '*.swift') shim/BundleModule.swift
echo BUILD_DONE
