# Mpinge Mobile v1 — Design Spec

**Status:** Agreed through grilling session, 2026-12-14
**Goal:** A native Android app (Kotlin Multiplatform + Compose Multiplatform) that is the mobile version of the Mpinge web storefront, visually consistent with the web app, running against the existing FastAPI backend. iOS targets are prepared but not built.

---

## 1. Product scope

### In scope (v1)
Customer storefront + account only. Admin stays web-only.

- **Shell:** bottom navigation with 4 tabs: **Home / Shop / Bag / Account**.
- **Screens:** Login, Register, Home, Shop, Product, Lookbook, Wishlist, Bag, Checkout, Account (Orders, Order detail, Notifications), Splash, error/empty states.
- **Order detail:** status timeline, MapLibre delivery map, encrypted chat, open-dispute action.
- **Auth:** guests may browse and fill the bag; **login/register is required before checkout**. The backend merges the guest cart on login (already implemented).
- **Payments:** all three methods mirroring the web, rendered from the backend's `mode` response:
  - `stripe` → Custom Tab to the Stripe Checkout URL, return via deep link, then poll order status.
  - `ozow` → Custom Tab to the returned URL (same handoff).
  - `m-pesa` → instruction screen (phone, paybill, reference, amount); order stays pending.
  - `pending_fallback` / `manual` → confirmation screen with pending order.
- **Wishlist:** local only (product slugs in DataStore), mirroring the web.
- **Notifications:** in-app only (list + unread handling). Push (FCM) is designed for but not built.
- **Chat:** WebSocket (Ktor) with polling fallback.
- **Checkout address:** SA address form + MapLibre pin picker. Backend extended so `lat`/`lng` are accepted by `AddressIn` and persisted by `order_service.py`.
- **PEP PAXI store picker** for delivery (existing `/delivery/stores` + `/delivery/route`).

### Out of scope (v1)
Admin area, push notifications, tablet/foldable layouts (phone-first, responsive), dark mode, iOS build, offline database.

---

## 2. Platform decisions

| Decision | Value |
|---|---|
| UI | Compose Multiplatform, shared UI in `commonMain` |
| Platforms | Android first; iOS targets declared (`iosX64`, `iosArm64`, `iosSimulatorArm64`) but not built |
| App name / ID | `Mpinge` / `com.mpinge.boutique` |
| SDK | minSdk 26, compileSdk 36, targetSdk 36 |
| Orientation | Portrait-first phones; layouts adapt to width |
| Project location | `mobile/` in this repo, single `:composeApp` module |
| JDK | 21 (installed) |
| Testing | Pragmatic core: unit tests for shared logic (Ktor MockEngine, kotlinx-coroutines-test, koin-test), few Compose UI tests for critical flows |
| API URL | Debug: `http://10.0.2.2:8000/api/v1` (overridable); Release: production HTTPS placeholder. Cleartext HTTP only in debug. |
| Token storage | Keystore-encrypted token (expect/actual `SecureTokenStore`); cart session + wishlist in plain DataStore |
| Theme | Light-only faithful mirror of `frontend/src/theme.css`; bundled Josefin Sans + Cormorant Garamond |

---

## 3. Architecture

```
mobile/
├── settings.gradle.kts / build.gradle.kts / gradle.properties
├── gradle/libs.versions.toml
└── composeApp/
    ├── build.gradle.kts
    └── src/
        ├── commonMain/
        │   ├── kotlin/com/mpinge/boutique/
        │   │   ├── App.kt
        │   │   ├── di/               Koin modules
        │   │   ├── data/
        │   │   │   ├── api/          HttpClientFactory, MpingeApi, ApiError, DTOs
        │   │   │   ├── local/        SecureTokenStore, KeyValueStore, WishlistStore
        │   │   │   └── repository/   Auth, Catalog, Cart, Checkout, Orders, Chat, Notifications, Delivery, Addresses
        │   │   ├── domain/model/     UI models mapped from DTOs
        │   │   ├── design/           MpingeTheme, Color, Type, Motion, Dimens, components/
        │   │   ├── navigation/       Routes.kt, MpingeNavHost.kt, TabBar
        │   │   └── ui/               feature packages (auth, home, shop, product, bag, checkout, account, chat)
        │   └── composeResources/     font/, drawable/
        ├── commonTest/
        ├── androidMain/              MainActivity, MpingeApplication, actuals (ApiConfig, SecureTokenStore, KeyValueStore, MapView)
        ├── androidUnitTest/ / androidInstrumentedTest/
        └── iosMain/                  actual stubs (not built on Windows)
```

**Patterns:** MVVM with `ViewModel` + `StateFlow` per screen; repositories expose `Flow`/`suspend`; DTOs (kotlinx.serialization) mapped to domain models; Koin DI.

### Library stack
Ktor Client (OkHttp on Android) + kotlinx.serialization · Koin 4 · androidx Navigation Compose (KMP) · Lifecycle ViewModel Compose · DataStore Preferences · Coil 3 · Compose Resources · MapLibre (Android actual).

---

## 4. Design system mapping (`frontend/src/theme.css` → Compose)

### Colors
| Token | Hex |
|---|---|
| canvas | `#FAF7F4` |
| stone | `#F2ECE6` |
| stoneDeep | `#E7DDD4` |
| blush | `#F3E6EC` |
| blushSoft | `#F8F0F3` |
| surface | `#FFFFFF` |
| ink | `#1E1419` |
| inkSoft | `#4E3D45` |
| inkMuted | `#7D6A73` |
| rose | `#8F2D56` |
| roseHover | `#742245` |
| roseDust | `#B87E84` |
| roseVivid | `#DA1884` |
| velvet | `#24151D` |
| velvetSoft | `#311D28` |
| border | `#E5D9DF` |
| borderStrong | `#D2C0C9` |
| gold | `#C4A46B` |

### Typography
- **Josefin Sans** 300/400 for UI; **Cormorant Garamond** 300/400 (incl. italics) for display/editorial.
- No bold: every heading/button weight resolves to 400 max (web rule `font-weight: 400 !important`).

### Motion
`ease = cubic-bezier(0.22, 1, 0.36, 1)` → Compose `CubicBezierEasing(0.22f, 1f, 0.36f, 1f)`; durations fast 180ms, base 320ms, slow 450ms, reveal 560ms; stagger 45ms; zoom 900ms.

---

## 5. API mapping (base `/api/v1`)

Auth header `Authorization: Bearer <jwt>`; cart header `X-Cart-Session` (response returns a new one on first add).

| Area | Endpoint | Method | Auth | Used by |
|---|---|---|---|---|
| Auth | `/auth/register` | POST | – | Register |
| Auth | `/auth/login` | POST | – | Login |
| Auth | `/auth/me` | GET/PATCH | JWT | Account |
| Auth | `/auth/logout` | POST | – | Account |
| Catalog | `/products` (category, subcategory, size, color, season, search, featured, min_price, max_price, sort) | GET | – | Shop |
| Catalog | `/products/meta/facets` | GET | – | Shop filters |
| Catalog | `/products/{slug}` | GET | – | Product |
| Cart | `/cart` | GET | optional | Bag |
| Cart | `/cart/items` | POST | optional | Product |
| Cart | `/cart/items/{id}` | PATCH/DELETE | optional | Bag |
| Cart | `/cart` | DELETE | optional | Bag |
| Checkout | `/checkout` | POST | optional (app requires login) | Checkout |
| Checkout | `/checkout/mock-pay/{order_id}` | POST | JWT | Checkout sandbox |
| Orders | `/orders` | GET | JWT | Account |
| Orders | `/orders/{id}` | GET | JWT | Order detail |
| Orders | `/orders/{id}/cancel` | POST | JWT | Order detail |
| Chat | `/orders/{id}/chat` | GET/POST | JWT | Chat |
| Chat | `/ws/orders/{id}/chat?token=` | WS | JWT | Chat |
| Disputes | `/disputes` | GET | JWT | Account |
| Disputes | `/orders/{id}/disputes` | POST | JWT | Order detail |
| Notifications | `/notifications` | GET | JWT | Account |
| Notifications | `/notifications/{id}/read` | PATCH | JWT | Account |
| Notifications | `/notifications/read-all` | POST | JWT | Account |
| Delivery | `/delivery/stores` | GET | – | Checkout |
| Delivery | `/delivery/route` | GET | – | Checkout map |
| Addresses | `/addresses` | GET/POST/PATCH/DELETE | JWT | Checkout |
| Config | `/storefront/config` | GET | – | Home/Checkout |
| Health | `/api/health` | GET | – | Diagnostics |

**Key DTOs** (from `app/schemas/__init__.py`): `TokenOut{access_token, token_type, user}`, `UserOut{id,name,email,phone,role,is_active,created_at}`, `ProductOut`, `ProductVariantOut`, `CartOut{items,item_count,subtotal,shipping,total,free_shipping_threshold,currency}`, `CheckoutIn`, `OrderOut{...,shipping_snapshot,items,delivery,payment,disputes,chat_count,google_maps_url,osm_url}`, `ChatMessageOut`, `DisputeOut`, `NotificationOut`.

**Known gaps recorded:**
- Ozow's fallback URL `{APP_URL}/checkout/ozow` has no matching web route today; the app opens whatever URL the backend returns.
- Stripe `success_url` points at the web URL; the app polls order status on return/resume instead of relying on a deep link from Stripe.
- Push notifications require a Firebase project + backend sending, deferred.

---

## 6. Milestones

| Milestone | Deliverable | Ledger |
|---|---|---|
| **M0 Foundation** | App launches: Gradle scaffold, theme + fonts, 4-tab shell, API client, DI, token store, placeholders | `docs/superpowers/plans/2026-12-14-mpinge-mobile-m0-foundation.md` |
| **M1 Catalog** | Home, Shop, Product, Lookbook with real data | plan written when M0 completes |
| **M2 Commerce** | Auth, Bag, Checkout (address + map pin, PEP picker, payments), order confirmation | later |
| **M3 Account** | Orders, Order detail (timeline/map/chat/dispute), Notifications | later |
| **M4 Polish** | Tests, states, motion, icon + splash | later |

Each milestone produces a runnable, testable app on its own.
