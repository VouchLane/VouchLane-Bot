# VouchLane

![VouchLane](banners/home.jpg)

A Telegram store for subscriptions and vouchers with a responsive storefront, web administration and reseller portal. One Python 3.12 service handles Telegram, HTTPS, fulfillment and payment callbacks. Supabase holds the catalog, inventory, customers, balances and orders.

**[Railway and Render setup in Hinglish](DEPLOY.md)** · [Fresh Supabase schema](schema.sql) · [Settings template](.env.example) · [Inventory guide](V61.md) · [Feature reference](FEATURES.md)

## Start a separate store

1. Create a new bot with @BotFather. Use **VouchLane • Digital Store** as the display name and upload [the profile picture](banners/avatar.png). Choose an available username ending in bot.
2. Run the complete schema once in a fresh Supabase project. Keep its service role key in the server environment.
3. Deploy [VouchLane/VouchLane-Bot](https://github.com/VouchLane/VouchLane-Bot) to **one** host with a public HTTPS domain and one running replica. Use the same Dockerfile for both providers. Set the new bot token, admin IDs and database credentials before starting.
4. Open Telegram and send `/start`. Configure support and add inventory in **Admin Panel → My products · Stock**. Configure payment providers before accepting paid orders.

## Included

- Telegram dashboard, category search, stock alerts, quantity pricing, order review, private delivery and receipts. The language selector keeps all seven existing languages.
- Wallet, promo codes, referral credit, verified invite rewards, UPI and supported crypto providers. Features requiring keys remain optional.
- The storefront opens in ivory, emerald and gold. A theme switch remembers the visitor's preference on the device. The home page includes a custom voucher illustration, featured tickets, category filters and a two-column mobile catalog.
- Saved items, wallet, checkout recovery, reseller API, stock and order administration. See `/api/docs` on your server.
- Gold monogram, six Telegram banners, custom emoji fallback, dark and light storefront themes. The Telegram app controls native chat colors. Replace a supported banner in **Admin Panel → Customize bot**. Removing the override restores the bundled art.
- Optional local design tooling in `tools/brand.py` regenerates banners from the SVG mark and bundled font using Playwright and Chromium.

## Development

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python demo.py
```

The demo at http://127.0.0.1:3000 uses simulated orders and payments. Never deploy the demo. Prebuilt frontend files are included. When changing JSX, run `npm ci` and `npm run build` inside `frontend`, then commit the updated bundles. See [licenses](licenses/) for third-party notices.
