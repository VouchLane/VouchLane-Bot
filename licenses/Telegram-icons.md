# VouchLane Telegram icons

The navigation sheet uses Phosphor 2.1.1 duotone paths with VouchLane styling.
See Phosphor.txt for the MIT license. Run `node tools/build_telegram_icons.cjs`
to rebuild the static button artwork.

The animated message artwork uses custom vector paths and keyframes in
`tools/build_motion.cjs`. With `svgpath@2.6.0` installed, run
`node tools/build_motion.cjs` from the repository root to rebuild
`banners/motion.json`. Each entry is a base64-encoded Telegram TGS file.

The brand sheet uses Simple Icons 13.21.0 and 11.15.0 (CC0, see Simple-Icons.md)
and Lobe Icons 1.107.0 (MIT, see Lobe-Icons.txt). Brand names and marks identify
the corresponding products and belong to their respective owners.

The following app icons come from the respective service websites.

- ElevenReader – https://elevenreader.io/apple-touch-icon.png
- ElevenLabs – https://elevenlabs.io/icon.svg
- Grok – grok.com
- Muse – muse.ai
- iLovePDF – www.ilovepdf.com
- PDF2Go – www.pdf2go.com
- JetBrains – www.jetbrains.com
- CapCut – www.capcut.com
- Pocket FM – www.pocketfm.com
- PopVPN – popvpn.app
- HMA – www.hidemyass.com
- Gaana – gaana.com via the Google favicon service
- Canva – www.canva.com

The PNG sheets contain up to eight 100×100 cells per row. Each JSON file lists keys in row-major order.
