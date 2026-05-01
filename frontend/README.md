# SmartWarehouse Frontend

<div align="center">

[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.2-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Vite](https://img.shields.io/badge/Vite-5.1-646CFF?logo=vite&logoColor=white)](https://vitejs.dev)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-3.4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com)

**Dashboard professionale per SmartWarehouse API** — gestione magazzino intelligente con RBAC granulare, MQTT real-time, WebSocket live alerts e state machine ordini.

</div>

---

## Indice

1. [Stack Tecnologico](#stack-tecnologico)
2. [Avvio Rapido](#avvio-rapido)
3. [Autenticazione](#autenticazione)
4. [Dashboard](#dashboard)
5. [Gestione Items](#gestione-items)
6. [Ordini & State Machine](#ordini--state-machine)
7. [Categorie & Fornitori](#categorie--fornitori)
8. [Legacy Inventory (Multi-DB)](#legacy-inventory-multi-db)
9. [RBAC Administration](#rbac-administration)
10. [MQTT Real-Time](#mqtt-real-time)
11. [WebSocket Live Alerts](#websocket-live-alerts)
12. [Design System](#design-system)
13. [Build Produzione](#build-produzione)

---

## Stack Tecnologico

| Tecnologia | Ruolo |
|------------|-------|
| **React 18** | UI library con hooks moderni |
| **TypeScript** | Type-safety end-to-end, zero `any` |
| **Vite** | Build tool ultra-veloce con HMR |
| **Tailwind CSS** | Utility-first styling, tema dark professionale |
| **React Router DOM** | SPA routing con route guard |
| **Recharts** | Grafici analytics interattivi |
| **Lucide React** | Icon set consistente e leggero |

---

## Avvio Rapido

### Prerequisiti
- Node.js `>= 18`
- Backend SmartWarehouse attivo su `http://localhost:8000`

### Installazione

```bash
cd Portfolio-Project/frontend
npm install
npm run dev
```

L'app sarà disponibile su **http://localhost:5173**.

> Se Vite ti assegna un'altra porta (es. `5174`), controlla che non ci siano processi zombie sulle porte 5173/5174:
> ```bash
> for p in 5173 5174; do lsof -tiTCP:$p -sTCP:LISTEN | xargs kill -9 2>/dev/null; done
> ```
> Oppure crea un file `.env.local` nella cartella `frontend/` per forzare URL fissi:
> ```bash
> VITE_API_URL=http://localhost:8000
> VITE_WS_URL=ws://localhost:8000/ws/alerts
> ```

---

## Autenticazione

Il sistema usa **JWT Bearer token** con permessi embeddati nel payload.

### Login

| Campo | Valore default |
|-------|----------------|
| Email | `admin@smartwarehouse.dev` |
| Password | `Admin1234!` |

```
POST /auth/login
Body: { "email": "...", "password": "..." }
Response: { "access_token": "eyJ...", "token_type": "bearer", "expires_in": 3600 }
```

Il token viene salvato in `localStorage` come `sw_token` e allegato automaticamente ad ogni richiesta API tramite header `Authorization: Bearer <token>`.

### Logout

Il logout è **client-side only**: rimuove il token dal localStorage e ricarica la pagina.

---

## Dashboard

La Dashboard è la home page post-login. Carica in parallelo:

```
GET /analytics/dashboard
GET /analytics/stock-levels?only_low_stock=true
```

### KPI Cards

| Card | API Field | Descrizione |
|------|-----------|-------------|
| Total Items | `total_items` | Conteggio SKU totali |
| Low Stock | `low_stock_items` | Evidenziato in **amber** quando > 0 |
| Stock Value | `total_stock_value` | Valore giacenza in € |
| Pending Orders | `orders_pending` | Ordini da processare |

### Grafici

- **Pie Chart** — Distribuzione ordini per stato (`PENDING` → `CANCELLED`)
- **Bar Chart** — Top 10 item sotto soglia di riordino, confronto `qty` (blu) vs `reorder_point` (rosso)

---

## Gestione Items

Pagina: `/items`

### Listare Items

```
GET /items?skip=0&limit=100&low_stock=true
```

La tabella mostra SKU, nome, categoria, fornitore, stock con indicatori visivi:

- **Amber dot** — `quantity_on_hand <= reorder_point`
- **Monospace SKU** — leggibilità codici prodotto

### Creare un Item

Clicca **Add Item**, compila il form:

```json
{
  "sku": "WH-2024-001",
  "name": "Industrial Sensor X200",
  "description": "Sensor IoT per monitoraggio temperatura",
  "barcode": "8001234567890",
  "unit_price": "149.99",
  "quantity_on_hand": 45,
  "reorder_point": 10,
  "category_id": 1,
  "supplier_id": 2
}
```

```
POST /items/
→ 201 Created + ItemRead
```

### Barcode Scan (Movimento Giacenza)

Clicca l'icona **scan** su una riga item:

```
POST /items/{item_id}/barcode-scan
Body:
{
  "quantity": 5,
  "movement_type": "INBOUND",
  "notes": "Carico dal fornitore"
}
```

Tipi di movimento supportati:

| Tipo | Effetto Stock |
|------|---------------|
| `INBOUND` | `+qty` |
| `RETURN` | `+qty` |
| `OUTBOUND` | `-qty` (min 0) |
| `ADJUSTMENT` | `-qty` (min 0) |

Ogni scan:
1. Aggiorna `quantity_on_hand` nel DB
2. Crea una riga in `stock_movements`
3. Pubblica evento **MQTT** su topic `warehouse/barcode_scan`
4. Broadcast **WebSocket** a tutti i client connessi

---

## Ordini & State Machine

Pagina: `/orders`

Gli ordini seguono una **macchina a stati rigida**:

```
PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED
           ↑_________↑__________↑
                        |
                     CANCELLED (da PENDING, CONFIRMED, PROCESSING, SHIPPED)
```

### Creare un Ordine

```
POST /orders/
Body:
{
  "order_type": "SALE",
  "customer_name": "Rossi Srl",
  "notes": "Consegna urgente",
  "items": [
    { "item_id": 1, "quantity": 3 },
    { "item_id": 5, "quantity": 1 }
  ]
}
```

Il backend:
- Calcola `total_amount` dalla somma di `unit_price * qty`
- Genera `order_number` automatico (`ORD-YYYYMMDD-XXXXXX`)

### Transizioni

| Stato corrente | Azione | Permesso richiesto | Effetto |
|----------------|--------|--------------------|---------|
| `PENDING` | **Confirm** | `orders:confirm` | Stato → `CONFIRMED` |
| `CONFIRMED` | **Process** | `orders:write` | Stato → `PROCESSING` |
| `PROCESSING` | **Ship** | `orders:ship` | Stato → `SHIPPED` + **decremento stock** |
| `SHIPPED` | **Deliver** | `orders:deliver` | Stato → `DELIVERED` |
| `PENDING`..`SHIPPED` | **Cancel** | `orders:cancel` | Stato → `CANCELLED` + **restore stock** se era `SHIPPED` |

> **Attenzione**: lo stock viene scalato solo alla transizione `ship`. Se cancello un ordine `SHIPPED`, il stock viene ripristinato. Cancello da `PROCESSING` → nessun tocco allo stock (non era ancora stato scalato).

---

## Categorie & Fornitori

### Categories (`/categories`)

CRUD semplice con permessi `items:read` / `items:write` / `items:delete`.

```
POST /categories/
{ "name": "Elettronica", "description": "Componenti elettronici" }
```

### Suppliers (`/suppliers`)

```
POST /suppliers/
{
  "name": "TechSupply Srl",
  "contact_email": "info@techsupply.it",
  "contact_phone": "+39 02 1234567",
  "address": "Via Roma 1, Milano"
}
```

---

## Legacy Inventory (Multi-DB)

Pagina: `/inventory`

Questa è una **vista read-only** su un secondo database **MariaDB** (legacy), separato dal PostgreSQL principale.

```
GET /inventory/legacy/
```

Nel mondo reale un'azienda ha già un gestionale vecchio — fatto 10 anni fa in PHP o Java — che gira su MySQL/MariaDB con le sue tabelle, i suoi codici, i suoi nomi campi strani.

Poi arriva il nuovo sistema (`SmartWarehouse`) su **PostgreSQL** con tabelle moderne, SKU puliti, relazioni clean.

La sezione **Legacy Inventory** è la finestra che il nuovo sistema apre sul vecchio: **legge in sola lettura** quei dati storici senza toccarli, senza rompere il vecchio software, senza fare migrazioni traumatiche.

### Perché serve?

Perché nel mondo reale non butti mai il gestionale vecchio dall'oggi al domani. Serve un **periodo di convivenza** dove il nuovo sistema legge il vecchio per:
- consultare giacenze storiche
- verificare ubicazioni fisiche (`warehouse_location`)
- fare confronti tra vecchio e nuovo

### Cosa dimostra tecnicamente?

Che il backend sa parlare con **due database diversi contemporaneamente**:
- **PostgreSQL** → dati nuovi (items, ordini, categorie)
- **MariaDB** → dati legacy (inventario storico)

Stessa API, due motori SQL diversi. È un pattern enterprise reale.

---

## RBAC Administration

Pagina: `/rbac` (visibile solo con permesso `rbac:admin`)

### Ruoli predefiniti

| Ruolo | Permessi |
|-------|----------|
| **viewer** | solo lettura items, orders, analytics, suppliers |
| **operator** | lettura + scrittura items, create/confirm orders |
| **manager** | operator + ship, deliver, cancel, analytics, suppliers write |
| **admin** | tutti i permessi, incluso RBAC management |

### Assegnare un ruolo

```
POST /rbac/users/{email}/roles/{role_name}
```

La UI mostra:
- Lista ruoli con descrizione
- Cloud tag dei permessi
- Form per assign/remove con feedback auto-dismissing (4s)

---

## MQTT Real-Time

MQTT è il **filo invisibile** che collega il magazzino fisico al software.

Pensalo come un **WhatsApp per macchine**: leggero, istantaneo, uno pubblica un messaggio su un "canale" e tutti gli altri in ascolto lo ricevono subito.

### Dove entra in gioco?

#### 1. Barcode Scan
Quando fai **Barcode Scan** su un item e registri un carico/scarico, il backend fa due cose:
- salva nel database PostgreSQL
- **spara un messaggio MQTT** su un topic `warehouse/barcode_scan`

Questo messaggio può essere letto da:
- un **terminale di magazzino** (tablet Android appeso allo scaffale)
- un **display LED** che mostra arrivi/uscite in tempo reale
- un **altro software** collegato all'azienda

Tu nel frontend lo vedi comparire nella **campanella degli alert** in alto a destra.

#### 2. Stock Alert automatici
Ogni 60 secondi il backend gira un controllo: guarda tutti gli item sotto la soglia di riordino e, se ne trova, pubblica un messaggio MQTT su `warehouse/stock_alert`.

Questo può scatenare:
- una **email automatica** al responsabile acquisti
- un **LED rosso** che si accende in magazzino
- un **bip** sul palmare del magazziniere

#### 3. Transizioni ordini
Quando un ordine passa a `SHIPPED` o `DELIVERED`, il backend pubblica un evento MQTT. Questo può agganciarsi a:
- il **sistema di spedizioni** (Bartolini, DHL, etc.)
- un **pannello di tracciamento** per il cliente

### In sintesi

| Cosa fai nel frontend | Cosa fa MQTT dietro |
|----------------------|---------------------|
| Scan barcode | Pubblica evento su topic `warehouse/barcode_scan` |
| Vedi alert giacenza bassa | Background worker ha pubblicato su `warehouse/stock_alert` |
| Spedisci ordine | Pubblica `order_delivered` per agganciare sistemi esterni |

MQTT è ciò che rende il sistema **reale e connesso al mondo fisico**, non solo un CRUD su database. È il ponte tra il software e i sensori, i terminali, i display e le altre macchine del magazzino.

---

## Toast Feedback System

Ogni azione distruttiva o di creazione mostra un **toast** in basso a destra:

| Tipo | Colore | Quando appare |
|------|--------|---------------|
| `success` | Verde | Ordine creato, item salvato, scan registrato |
| `error` | Rosso | Errore API, validazione fallita |
| `info` | Grigio | Messaggi generici |

I toast si auto-eliminano dopo **3.5 secondi** con animazione `slide-in`. Il sistema è implementato con un context React globale (`ToastContext`) senza librerie esterne.

## WebSocket Live Alerts

Endpoint: `ws://localhost:8000/ws/alerts`

### Eventi ricevuti

| Evento | Trigger | Payload esempio |
|--------|---------|-----------------|
| `barcode_scan` | Scan item | `{ "event": "barcode_scan", "sku": "WH-001", "quantity": 5, "type": "INBOUND", "by": "admin@..." }` |
| `stock_alert` | Background worker (ogni 60s) | `{ "event": "stock_alert", "sku": "WH-001", "quantity_on_hand": 3, "reorder_point": 10 }` |
| `order_confirmed` | Transizione ordine | `{ "order_id": "...", "by": "admin@..." }` |
| `order_delivered` | Transizione ordine | `{ "order_id": "...", "by": "admin@..." }` |

### UI

- **Header badge** — pillola "Live" verde con glow quando connesso, "Offline" rosso quando disconnesso
- **Header (campanella)** — dropdown con ultimi 20 eventi in tempo reale
- **Auto-reconnect** — se il WS cade, si riconnette automaticamente dopo 5s

---

## Design System

### Colori

| Token | Uso |
|-------|-----|
| `slate-950` | Sfondo principale |
| `slate-900` | Card background |
| `slate-800` | Border, hover stati |
| `primary-600` | Azioni principali, accenti |
| `amber-400` | Warning (low stock) |
| `emerald-400` | Success (WS online, delivered) |
| `red-400` | Danger (offline, cancellato) |

### Componenti CSS

```css
.card     /* bg-slate-900 border border-slate-800 rounded-xl */
.btn-primary   /* bg-primary-600 text-white rounded-lg */
.input    /* bg-slate-900 border-slate-700 rounded-lg */
.badge    /* pill per stati ordine */
```

### Animazioni

| Classe | Effetto | Dove usata |
|--------|---------|------------|
| `animate-fade-in` | Dissolvenza + slide Y | Dropdown header, modali |
| `animate-slide-in` | Slide da destra | Toast notifications |
| `animate-pop` | Scale up | Modali aperti |
| `hover:shadow-md` + `translateY(-1px)` | Sollevamento | Card in dashboard |
| `active:scale-[0.98]` | Pressione | Tutti i bottoni |
| `animate-pulse` | Pulsazione | Badge WS, dot notifica |

---

## Build Produzione

```bash
npm run build
```

Output in `dist/`:
- `index.html`
- `assets/*.js` (app bundle)
- `assets/*.css` (tailwind compiled)

Puoi servire `dist/` con qualsiasi static server (nginx, Vercel, Netlify, S3).

### Variabili d'Ambiente

Crea un file `.env` nella cartella `frontend/` se vuoi override:

```bash
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws/alerts
```

---

<div align="center">

**Portfolio Project** — costruito con lo stesso stack e gli stessi pattern usati in produzione su `ops_api`.

</div>
