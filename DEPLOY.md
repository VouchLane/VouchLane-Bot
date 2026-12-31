# VouchLane ko Railway ya Render par deploy karein

## 1. Naya store taiyar karein

- Telegram mein official **@BotFather** par `/newbot` se **VouchLane • Digital Store** banayein. Available username choose karein. `/setuserpic` mein [avatar.png](banners/avatar.png) upload karein. Purane bot ka token reuse na karein.
- Supabase mein **naya project** banayein. SQL Editor mein poori [schema.sql](schema.sql) file ek baar run karein. Ismein v68 tak ke changes included hain. Fresh install ke liye upgrade files alag se chalane ki zaroorat nahi hai. `select public.store_ready_v60();` ka result true aana chahiye.
- [VouchLane/VouchLane-Bot](https://github.com/VouchLane/VouchLane-Bot) ki `main` branch use karein. Yeh public repo hai. Apni real `.env` file kabhi commit na karein.

## 2. Server variables

[.env.example](.env.example) mein names diye hain. Real values sirf hosting dashboard ke Variables ya Environment section mein set karein. Token, service role key aur passwords ko chat, screenshots ya GitHub mein share na karein.

| Variable | Kya set karein |
|---|---|
| BOT_TOKEN | Naye bot ka BotFather token |
| ADMIN_IDS | Telegram numeric user IDs, comma se separate karein |
| SUPABASE_URL | Naye project ka HTTPS project URL |
| SUPABASE_KEY | Naye project ki legacy service_role JWT key, server only |
| WEB_SECRET | Stable random secret. Render Blueprint ise generate karta hai |
| ADMIN_WEB_PASSWORD | Web admin ke liye alag strong password. Render Blueprint mein generated value dashboard par milegi |
| SUPPORT_USERNAME | Support ka Telegram username |
| CUPPON_API_KEY | Supplier catalog ke liye optional. Apne stock ke liye blank rakhein |
| INR_PER_USD, MARKUP_PERCENT | Actual conversion rate aur supplier markup verify karein. Initial defaults 90 aur 20 hain |

Railway par dono secrets ke liye alag-alag `openssl rand -hex 32` values use kar sakte hain. `PORT` hosting platform dega. `python main.py` automatically start hota hai. Sirf ek replica aur ek active host rakhein.

## 3. Ek host choose karein

### Railway

1. New Project → Empty Project → GitHub Repo se **VouchLane/VouchLane-Bot** connect karein. Root folder wahi ho jahan Dockerfile aur railway.json hain.
2. Variables tab mein [suggested variables](https://docs.railway.com/variables#suggested-variables) check karein. Railway root ki `.env.example` se names suggest kar sakta hai. Upar di gayi values khud bharein aur save karein. Settings → Networking → Public Networking → Generate Domain karein. Platform ka `RAILWAY_PUBLIC_DOMAIN` HTTPS URL mein automatically convert hoga. Domain ke bina first build start fail ho to domain set karke redeploy karein.
3. Deploy changes. `/health` par HTTP 200 aur `ok` check karein. GitHub branch main ke automatic deploys enabled rakhein.

### Render

1. New → Blueprint se **VouchLane/VouchLane-Bot** connect karein. [render.yaml](render.yaml) Docker web service, health check aur generated secrets configure karta hai.
2. Chaar required values fill karke Apply karein. Optional settings Environment mein add karein. `RENDER_EXTERNAL_URL` automatically milta hai.
3. Free instance idle hone par sleep kar sakta hai. 24/7 Telegram aur payment processing ke liye always-on plan choose karein. Plan charges provider par check karein.

### Public URLs

`WEBHOOK_BASE_URL` optional public HTTPS origin hai, jaise `https://store.example.com`. Ismein path ya webhook secret na daalein. Payment callbacks aur API links ke liye ye override use hota hai. Telegram updates aur invite verification ke liye platform domain preferred hai. Sirf website ke custom domain ke liye `WEBSITE_URL` set karein. Domain pehle provider mein connect karein. Local machine par public URL blank hone par bot polling mode use karta hai, isliye live bot token ke saath local copy na chalayein.

## 4. Payments aur orders

- Razorpay UPI ke liye `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` aur `RAZORPAY_WEBHOOK_SECRET` set karein. Dashboard mein `qr_code.credited` event ko `https://YOUR-HOST/ipn/razorpay` se connect karein.
- Self-hosted UPI ke liye `UPI_ID`, `UPI_PAYEE_NAME`, `UPI_WEBHOOK_SECRET` aur trusted bank confirmation feed chahiye. Signed callback path `/ipn/upi` hai. Sirf screenshot dekhkar wallet credit na karein.
- CCPayment ke liye [setup guide](CCPAYMENT_SETUP.md) aur `/ipn/ccpayment` use karein. CryptoBot aur Binance Pay ke credentials alag hain. Sirf enabled providers configure karein.
- Email verification aur recovery ke liye SMTP variables configure karein. SMTP ke bina email signup bina verification ke chalega.
- Test mode mein pehle order, wallet credit, duplicate callback, delivery aur receipt verify karein. Supplier timeout ya uncertain order ko review queue mein supplier reference se check karein. Result confirm hone se pehle dobara order ya refund na karein.

## 5. Launch aur hosting switch

- `/health`, `/`, `/w/api/products`, `/admin`, `/reseller/panel` aur `/api/docs` verify karein. Admin password blank rakhne par web admin disabled hai. Website disabled hone par bhi `/health` available hai.
- Telegram `/start`, language, support, wallet, test product aur My Orders check karein. Logs mein Telegram webhook registration ka host verify karein.
- Switch ke liye pehle pending payments reconcile karein, Supabase backup lein aur purane **VouchLane host** ko stop karein. Uske auto-deploys bhi disable karein. Naye host par wahi VouchLane database, bot token aur secrets use karein. Platform-specific URLs copy na karein. Fresh schema dobara na chalayein.
- Custom domain, callback URLs aur provider whitelists update karein. Naya host startup par Telegram webhook khud register karta hai. Session confirmations, OTPs aur temporary prompts ko restart ke baad repeat karna pad sakta hai. Balances aur orders Supabase mein rahenge. Rollback mein bhi pehle active service stop karein.

## Local demo

Use a clean virtual environment. From the extracted project directory run

```sh
python -m pip install -r requirements.txt
python demo.py
```

Open `http://127.0.0.1:3000/`. Create an account with made-up details, for example an address ending in `@example.invalid`. Each demo account starts with 50 test USDT. Products, wallet credits and deliveries are simulated. Restarting the demo clears its in-memory data. Browser carts and saved products stay on the device. The QR encodes a non-payment sample. Try 10 USDT with Order ID `DEMO-ORDER-10` once per demo process. This entry point is for local review only.

## Repeatable checks

- Run `python -m unittest discover -s tests -v` for offline API tests.
- Run `python tests/motion.py` to check the scroll effects, sticky filters, mobile header, back-to-top control and reduced motion.
- Run `python tests/payments.py` with a fresh demo process, Playwright and Chromium to check QR download and resume, Binance Pay, duplicate claims and returning to checkout.
- Run `python tests/browser.py` with the demo running, Python Playwright and Chromium installed. Use a fresh demo process if you hit the signup throttle.
- Run `tests/store.sql` only in an isolated test database after the schema is installed. It checks reservation, refunds, duplicate submissions, wallet linking, payment credit and review handling, then rolls back its test rows.

- Run `docker build -t vouchlane:test .` and then `sh tests/hosting.sh` to simulate both hosts with the storefront enabled and disabled. The smoke tests disable external networking and mock Telegram and Supabase.

## Telegram custom emoji

Set `VOUCHLANE_EMOJIS=1` to register the two bundled custom emoji packs for the bot.
The lowest numeric Telegram ID in `ADMIN_IDS` owns the sets and must have started the bot.
Telegram emoji sets are shareable. Only the included icons are uploaded, never customer or order data.
A pack is registered once per version. Settings in the admin emoji picker are retained on normal restarts.
The client must support Telegram custom emoji and the bot must be eligible to use them.
