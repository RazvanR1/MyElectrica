# MyElectrica România pentru Home Assistant / for Home Assistant

🇷🇴 [Română](#română) · 🇬🇧 [English](#english)

[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/RazvanR1/MyElectrica/actions/workflows/validate.yml/badge.svg)](https://github.com/RazvanR1/MyElectrica/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Română

Integrare neoficială pentru contul [myelectrica.ro](https://www.myelectrica.ro):
sold, facturi, scadențe, plăți, indexul contorului și **trimiterea autocitirii**
direct din Home Assistant. Gratuită, open source, fără licență plătită.

> Proiect al comunității, neafiliat cu Electrica S.A. Folosește API-ul
> portalului myelectrica.ro, care se poate schimba fără anunț.

### Instalare

#### HACS

1. HACS → ⋮ → **Custom repositories** → adaugă
   `https://github.com/RazvanR1/MyElectrica`, categoria **Integration**.
2. Caută **MyElectrica România** → **Download**.
3. Repornește Home Assistant.

#### Manual

Copiază `custom_components/myelectrica_ro` în `config/custom_components/` și
repornește Home Assistant.

### Configurare

**Setări → Dispozitive și servicii → Adaugă integrare → MyElectrica România**,
apoi e-mailul și parola de pe myelectrica.ro. Toate locurile de consum (NLC)
sunt descoperite automat; fiecare devine un dispozitiv separat.

- **Opțiuni:** intervalul de actualizare (implicit 6 ore, între 1 și 24).
- **Reconfigurare:** schimbi parola fără să pierzi entitățile sau istoricul.
- Dacă parola nu mai e acceptată, Home Assistant îți cere automat parola nouă.

### Entități (pentru fiecare loc de consum)

| Entitate | Tip | Descriere |
| --- | --- | --- |
| Sold de plată | senzor (RON) | Soldul contului; atribut: facturile neachitate |
| Ultima factură | senzor (RON) | Valoarea ultimei facturi; atribut: istoric 12 facturi |
| Scadență | senzor (dată) | Cea mai apropiată scadență neachitată |
| Index contor | senzor (kWh) | Ultimul index; atribut: istoric citiri |
| Data ultimei citiri | senzor (dată) | |
| Început / Sfârșit autocitire | senzor (dată) | Perioada de transmitere a indexului |
| Consum convenit anual | senzor (kWh) | Plus profilul lunar ca atribut |
| Ultima plată | senzor (RON) | Plus istoric 12 plăți |
| Facturi restante | binary sensor | Pornit dacă o factură e neachitată după scadență |
| Perioadă autocitire | binary sensor | Pornit cât timp poți trimite indexul |
| Index de trimis | number | Indexul pe care vrei să-l trimiți |
| Trimite index | buton | Trimite autocitirea la Electrica |

**Index contor** are `state_class: total_increasing`, deci poate fi adăugat în
**Energy Dashboard**. Electrica citește contorul rar, așa că graficul va avea
puncte doar la datele citirilor.

Numele entităților urmează limba setată în Home Assistant (română sau engleză).

### Autocitire

1. Scrie indexul în **Index de trimis**.
2. Apasă **Trimite index**.

Integrarea refuză trimiterea dacă nu ai setat o valoare, dacă perioada de
autocitire e închisă, dacă indexul e mai mic decât ultima citire sau dacă
seria contorului nu e cunoscută. Nu trimite niciodată nimic automat.

Exemplu de automatizare care îți amintește când se deschide perioada:

```yaml
automation:
  - alias: Amintire autocitire Electrica
    triggers:
      - trigger: state
        entity_id: binary_sensor.str_exemplu_1_perioada_autocitire
        to: "on"
    actions:
      - action: notify.notify
        data:
          message: "Poți trimite indexul la Electrica."
```

### Depanare

Activează jurnalele detaliate:

```yaml
logger:
  logs:
    custom_components.myelectrica_ro: debug
```

Pentru un raport de problemă, descarcă **Diagnostics** din pagina integrării:
datele personale (e-mail, parolă, NLC, cod client, adresă, serie contor) sunt
mascate automat.

---

## English

Unofficial integration for your [myelectrica.ro](https://www.myelectrica.ro)
account: balance, invoices, due dates, payments, meter index and **meter
reading submission** straight from Home Assistant. Free, open source, no paid
licence.

> Community project, not affiliated with Electrica S.A. It uses the API behind
> the myelectrica.ro portal, which may change without notice.

### Installation

#### HACS

1. HACS → ⋮ → **Custom repositories** → add
   `https://github.com/RazvanR1/MyElectrica`, category **Integration**.
2. Search for **MyElectrica România** → **Download**.
3. Restart Home Assistant.

#### Manual

Copy `custom_components/myelectrica_ro` into `config/custom_components/` and
restart Home Assistant.

### Configuration

**Settings → Devices & services → Add integration → MyElectrica România**,
then enter your myelectrica.ro e-mail and password. Every consumption point
(NLC) is discovered automatically and becomes its own device.

- **Options:** update interval (default 6 hours, between 1 and 24).
- **Reconfigure:** change the password without losing entities or history.
- If the password stops working, Home Assistant asks for the new one.

### Entities (per consumption point)

| Entity | Type | Description |
| --- | --- | --- |
| Amount due | sensor (RON) | Account balance; attribute: unpaid invoices |
| Last invoice | sensor (RON) | Latest invoice amount; attribute: last 12 invoices |
| Due date | sensor (date) | Nearest unpaid due date |
| Meter index | sensor (kWh) | Latest index; attribute: reading history |
| Last reading date | sensor (date) | |
| Self-reading start / end | sensor (date) | Window for submitting the index |
| Agreed annual consumption | sensor (kWh) | Plus the monthly profile as an attribute |
| Last payment | sensor (RON) | Plus the last 12 payments |
| Overdue invoices | binary sensor | On when an invoice is unpaid past its due date |
| Self-reading window | binary sensor | On while you can submit the index |
| Index to submit | number | The reading you want to send |
| Submit index | button | Sends the reading to Electrica |

**Meter index** has `state_class: total_increasing`, so it can be added to the
**Energy dashboard**. Electrica reads the meter rarely, so the graph only has
points on reading dates.

Entity names follow your Home Assistant language (Romanian or English).

### Meter reading submission

1. Enter the reading in **Index to submit**.
2. Press **Submit index**.

The integration refuses to send if no value is set, if the self-reading window
is closed, if the reading is lower than the last one, or if the meter serial is
unknown. It never sends anything automatically.

### Troubleshooting

Enable debug logs:

```yaml
logger:
  logs:
    custom_components.myelectrica_ro: debug
```

For a bug report, download **Diagnostics** from the integration page: personal
data (e-mail, password, NLC, client code, address, meter serial) is masked
automatically.
