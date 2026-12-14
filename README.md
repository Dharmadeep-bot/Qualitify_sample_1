# Qualitify sample 1: a shop API with a few bad parts

A small Flask shop API (catalogue, checkout with coupons, payments, refunds, webhooks, receipts, exports and
report layouts), split into layers the way a real service is. It is written the way it should be, with a few
problems mixed in, the way they show up in real code. Qualitify should flag those problems and leave the good
code alone. Do not deploy it. All keys in it are fake.

```
shopapp/
  __init__.py            create_app(): the app factory
  __main__.py            local development server
  config.py              settings from the environment
  api/                   HTTP layer
    __init__.py          error replies, security headers, blueprints
    guards.py            sign-in, admin and ownership checks
    inputs.py            reading request bodies
    rate_limit.py        sliding-window limit on sign-in attempts
    session.py           POST /login
    catalog.py           GET /products, /products/search
    checkout.py          POST /checkout
    orders.py            /orders: list, view, receipt, pay
    admin.py             /admin: coupons, stock, refunds, exports, report layouts
    webhooks.py          POST /webhooks/payments
  services/              use cases and outside providers
    auth.py              passwords and signed sessions
    checkout.py          placing an order
    payments.py          charges and refunds at the payment provider
    notifications.py     receipt emails
    webhooks.py          verifying and applying provider events
    reports.py           summaries, CSV exports, report layouts
    audit.py             the audit trail
  domain/                business rules, no I/O
    money.py  cart.py  coupons.py  refunds.py
  data/                  SQLite access, bound parameters
    database.py  users.py  products.py  orders.py  coupons.py  audit.py  webhook_events.py
tests/                   the behaviour that is tested
```

## Run

```
pip install -r requirements-dev.txt
set SHOP_SIGNING_KEY=<at least 32 random characters>
set SHOP_WEBHOOK_SECRET=<at least 32 random characters>
set SHOP_PAYMENT_URL=https://payments.example.com
set SHOP_PAYMENT_API_KEY=<from your provider>
set SHOP_MAIL_URL=https://mail.example.com/send
set SHOP_MAIL_API_KEY=<from your provider>
python -m shopapp
python -m pytest
```
