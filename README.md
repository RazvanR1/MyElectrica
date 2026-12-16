# MyElectrica România pentru Home Assistant

[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/RazvanR1/MyElectrica/actions/workflows/validate.yml/badge.svg)](https://github.com/RazvanR1/MyElectrica/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Integrare neoficială pentru contul [myelectrica.ro](https://www.myelectrica.ro):
sold, facturi, scadențe, plăți, indexul contorului și **trimiterea autocitirii**
direct din Home Assistant. Gratuită, open source, fără licență plătită.

> Proiect al comunității, neafiliat cu Electrica S.A. Folosește API-ul
> portalului myelectrica.ro, care se poate schimba fără anunț.

## Instalare

### HACS

1. HACS → ⋮ → **Custom repositories** → adaugă
   `https://github.com/RazvanR1/MyElectrica`, categoria **Integration**.
2. Caută **MyElectrica România** → **Download**.
3. Repornește Home Assistant.

### Manual

Copiază `custom_components/myelectrica_ro` în `config/custom_components/` și
repornește Home Assistant.

## Configurare

**Setări → Dispozitive și servicii → Adaugă integrare → MyElectrica România**,
apoi e-mailul și parola de pe myelectrica.ro. Toate locurile de consum (NLC)
sunt descoperite automat; fiecare devine un dispozitiv separat.

- **Opțiuni:** intervalul de actualizare (implicit 6 ore, între 1 și 24).
- **Reconfigurare:** schimbi parola fără să pierzi entitățile sau istoricul.
- Dacă parola nu mai e acceptată, Home Assistant îți cere automat parola nouă.

## Entități (pentru fiecare loc de consum)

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

## Autocitire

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

## Depanare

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

Unofficial Home Assistant integration for Electrica Romania's
[myelectrica.ro](https://www.myelectrica.ro) customer portal. Install through
HACS (custom repository, category *Integration*), then add **MyElectrica
România** and sign in with your myelectrica.ro e-mail and password. Each
consumption point (NLC) becomes a device with balance, invoices, due date,
payments, meter index, self-reading window and a button to submit a meter
reading.
