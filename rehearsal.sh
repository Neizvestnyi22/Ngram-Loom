#!/bin/bash
# Goes through what the long build reaches only at its end: compiling the screens and making the package.
# Libraries without code stand in for the app, so a fault here is seen in minutes. The package itself is not kept.
set -euo pipefail
app="$(cd "$1" && pwd)"
work="$(mkdir -p "$2" && cd "$2" && pwd)"
host="$app/packages/TelegramHost"
clang="$(echo "$ANDROID_NDK_HOME"/toolchains/llvm/prebuilt/*)/bin/aarch64-linux-android28-clang"
products="$work/products"
mkdir -p "$products" "$work/host" "$work/out/media-native/lib"

swift build --help-hidden | grep -iE -A1 'keep-going|continue|after-err' || true

(
    export LOOM_PORTABLE=1 LOOM_ANDROID_HOST="$work/host" TELEGRAM_ANDROID_MEDIA_NATIVE="$work/out/media-native/lib" TELEGRAM_ENGINE="$work"
    screens=(swift build --package-path "$app/packages/LoomTelegram" --scratch-path "$work/screens" -c release)
    "${screens[@]}" --product loom-screens --jobs "$(nproc)"
    tool="$("${screens[@]}" --show-bin-path)/loom-screens"
    swift build --package-path "$app/packages/Loom" --scratch-path "$work/plans" -c release --target LoomLayoutPlans --jobs "$(nproc)"

    resources="$app/packages/LoomTelegram/Sources/LoomTelegram/Resources"
    failed=0 made=0
    while read -r folder; do
        target="$(basename "$(dirname "$folder")")"
        package="${folder#"$app/packages/"}"; package="${package%%/*}"
        output="$products/${package}_$target.bundle/$(basename "$folder")"
        mkdir -p "$(dirname "$output")"
        case "$folder" in
            */Icons) command=("$tool" --icons "$folder" "$output") ;;
            *) command=("$tool" "$folder" "$output" "$work/cache/$package-$target" "$resources/TelegramLibraries.json") ;;
        esac
        if "${command[@]}" > "$work/said.txt" 2>&1; then made=$((made + 1)); else failed=$((failed + 1)); echo "error: $folder"; tail -5 "$work/said.txt"; fi
    done < <(grep -rl LoomScreensPlugin "$app/packages" --include=Package.swift | xargs -n1 dirname | while read -r package; do
        find "$package/Sources" -type d \( -name Loom -o -name Icons \) | while read -r folder; do
            if compgen -G "$folder/*.loom" > /dev/null || { [[ "$folder" == */Icons ]] && compgen -G "$folder/*.svg" > /dev/null; }; then echo "$folder"; fi
        done
    done | sort -u)
    echo "$made folders of screens compiled, $failed failed"
    [[ "$failed" = 0 && "$made" -gt 0 ]]
)

echo 'int stand_in(void) { return 0; }' > "$work/stand_in.c"
stand_in() { "$clang" -shared -fPIC -Wl,-soname,"$(basename "$1")" -Wl,--no-as-needed "$work/stand_in.c" -o "$1" -L"$SWIFT_RUNTIME" -lswiftCore -lFoundation; }
for library in "$products"/lib{Telegram,ImageDecodeService,LottieRenderService}.so "$work/host/libloomhost.so"; do stand_in "$library"; done
env -u TELEGRAM_ENGINE -u ENGINE SKIP_SWIFT=1 CONFIGURATION=release JOBS="$(nproc)" PRODUCTS="$products" SCRATCH="$work/out" LOOM_ANDROID_HOST="$work/host" bash "$host/Android/build.sh"
unzip -l "$work/out/TelegramAndroid.apk" | grep -E 'lib/arm64-v8a/lib(Telegram|loomhost|Foundation)[.]so|assets/app[.]tar|classes[.]dex'
"$ANDROID_HOME/build-tools/36.0.0/aapt2" dump badging "$work/out/TelegramAndroid.apk" | grep -E "^package: name='org.ngram.loom'|^application-label:'Ngram Loom'"
echo "The rehearsal went well"
