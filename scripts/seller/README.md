# Neesmo seller service

Small stdlib-only Python service for the owner's server. It turns a paid Stripe Payment Link purchase into a signed
Neesmo license key. Separate from the buyer app. The app checks these keys offline (`vega/license.py` `verify()`).

## How it works
1. Buyer pays on a Payment Link. Stripe redirects to `https://<host>/thanks?session_id={CHECKOUT_SESSION_ID}`.
2. `/thanks` fetches the Checkout Session from Stripe, requires `payment_status == "paid"`, maps the payment link
   (or price) to an edition via `config.json`, and signs ONE key per session with `NEESMO_SELLER_KEY`
   (default `~/.config/neesmo-seller/license_private.pem`). Stored in `<data>/keys.sqlite`; a reload shows the same key.
3. The page shows the key, a copy button, a 1-hour signed download link to the zip, and install steps.
4. Optional `POST /stripe/webhook` issues the key on `checkout.session.completed` even if the buyer closes the tab.
5. Key payload: `{id, plan:"pro", to, edition, issued}`. The app refuses a key whose edition differs from the build's
   `NEESMO_EDITION` (the "director" build accepts both).

## Run
From the repo root:
    cp scripts/seller/config.example.json scripts/seller/config.json   # fill in plink_ ids and zip paths (git-ignore it)
    STRIPE_SECRET_KEY_FILE=/root/.config/neesmo-seller/stripe.key \
    STRIPE_WEBHOOK_SECRET_FILE=/root/.config/neesmo-seller/webhook.secret \
    python3 -m scripts.seller serve --host 127.0.0.1 --port 8090
Put it behind a public HTTPS reverse proxy (Caddy/nginx/Cloudflare Tunnel) pointing at 127.0.0.1:8090. Wrap the command
in a systemd unit (`Restart=always`, `EnvironmentFile=` with the vars below) or your usual pattern.

Env: `STRIPE_SECRET_KEY` or `STRIPE_SECRET_KEY_FILE` (required), `STRIPE_WEBHOOK_SECRET[_FILE]` (webhook only),
`NEESMO_SELLER_KEY` (private key path), `NEESMO_SELLER_CONFIG`, `NEESMO_SELLER_DATA` (default `~/.config/neesmo-seller/data`),
`NEESMO_SELLER_DL_SECRET` (optional; otherwise a random one is kept in the data dir).
Config: `editions.<youtube|instagram>.payment_links` (plink_ ids, from the Payment Link's dashboard URL), optional `prices`
(price_ ids), `zip` (path to the latest buyer zip, e.g. from `dist/`; update when you release).

## Stripe dashboard
Managed Payments (Stripe is merchant of record and handles VAT; Italy is eligible, downloadable software is allowed):
- Settings > Managed Payments (https://dashboard.stripe.com/settings/managed-payments): turn it on and pass the review.
- Each product: tax code `txcd_10202000` "Downloadable Software - personal use" (marked "Eligible for Managed Payments").
- Create NEW Payment Links with "Enable Managed Payments" ticked (an existing link cannot be switched). Put the new
  plink_ ids in config.json and the new buy.stripe.com URLs on the site. Receipts and refund requests go through Link;
  answer support requests within 48 hours or Stripe may refund on its own.
- Payment Link (each edition) > After payment > "Don't show confirmation page, redirect customers to your website" >
  `https://<host>/thanks?session_id={CHECKOUT_SESSION_ID}`.
- Developers > API keys > create a restricted key with only "Checkout Sessions: Read". Save it to the key file.
- Webhook (optional): endpoint `https://<host>/stripe/webhook`, event `checkout.session.completed` (and
  `checkout.session.async_payment_succeeded` if you take delayed methods); copy its signing secret to the secret file.

## Refunds and lost keys
    python3 -m scripts.seller revoke <key | key id | cs_... session id>
    python3 -m scripts.seller list
Revoking stops the thanks page and downloads and lists the key id in `GET /revoked.json`. The app does NOT check that
list: signed keys never call home by design, so a revoked key keeps working offline. Making the app poll it would break that
promise; decide separately. Lost keys: `/lost` just tells the buyer to email assistance@neesmo.eu (no self-serve resend).

## Test
    python3 -m unittest scripts.seller.test_seller   # throwaway keys, fake Stripe on localhost
