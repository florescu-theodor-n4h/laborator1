# AGENTS.md - instructiuni pentru agenti AI

Acest fisier descrie regulile proiectului pentru agentii AI care lucreaza in
repository (Claude Code, Copilot, Codex, Cursor etc.). Oamenii gasesc
aceleasi informatii in README.md.

## Proiectul

Laborator de Grafica pe Calculator (GPC), facultate. Doua parti independente:

| Folder | Ce contine | Limbaj |
|---|---|---|
| `ProiectLaboratorGPC1/` | exercitii de laborator C# (tipuri, enum-uri, tablouri, `ref`/`out`) | C#, .NET (`net7.0`) |
| `SistemSolarBlender/` | script Blender care construieste un sistem solar animat in bucla | Python (`bpy`) |

`SistemSolarBlender/EXPLICATIE.md` explica in detaliu scriptul Blender:
formulele, ierarhia de obiecte, bucla perfecta. Citeste-l inainte sa modifici
scriptul.

## Comenzi

```bash
# Compilare C# (SDK-ul .NET 8 compileaza si tinta net7.0)
dotnet build laborator1.sln

# Rulare exercitii C#
dotnet run --project ProiectLaboratorGPC1

# Test script Blender (fara interfata; bpy 5.3 necesita Python 3.13)
pip install bpy==5.3.0
python SistemSolarBlender/tests/test_scena.py
```

CI (`.github/workflows/ci.yml`) ruleaza aceleasi comenzi la fiecare pull
request. Ruleaza-le local inainte de a declara o modificare terminata.

## Reguli

- **Comentariile si documentatia: in limba romana, fara diacritice** (litere
  simple a, i, s, t in loc de cele cu caciula, cedila sau virgula). Numele de
  variabile si functii din Python raman in engleza.
- **Mesajele de commit: in romana, la imperativ, fara diacritice**, de ex.
  "Adauga ...", "Repara ...". Primul rand scurt, apoi un paragraf cu motivul.
- **Commit-uri mici**: fiecare commit face un singur lucru si lasa proiectul
  functional (compileaza, testele trec).
- **Codul din `ProiectLaboratorGPC1/` este exercitiul studentului.** Nu il
  rescrie, nu il "curata" si nu reformata. Modifica doar ce se cere explicit
  si spune ce ai schimbat.
- Nu adauga fisiere generate (`bin/`, `obj/`, `.vs/`, `__pycache__/`,
  `*.blend1`); sunt deja in `.gitignore`.

## Scriptul Blender (`SistemSolarBlender/solar_system.py`)

- Numerele din scena **se calculeaza din date astronomice reale** prin
  functiile `scene_distance`, `scene_radius` si `loop_revs`. Nu introduce
  constante "magice" pentru o singura planeta. Schimba datele sau parametrii
  documentati de la inceputul fisierului.
- Numarul de rotatii trebuie sa fie **intreg**, altfel bucla de animatie
  sare. `loop_revs()` se ocupa de asta, deci foloseste-o.
- Ierarhia `Pivot -> Anchor -> Planeta` tine axa inclinata fixa in spatiu.
  Nu parenta planetele direct de pivot.
- Creeaza obiectele prin `bpy.data` si `bmesh`, nu prin `bpy.ops`: operatorii
  depind de contextul interfetei si nu merg la fel in `--background`.
- Scriptul trebuie sa mearga pe Blender 4.x si 5.x. Protejeaza API-urile
  care difera intre versiuni (`hasattr`, `bpy.app.version`), cum face deja
  `enable_nodes()`.
- `validate_layout()` ruleaza inainte de `clear_scene()`. Pastreaza aceasta
  ordine, ca o configuratie gresita sa nu stearga fisierul utilizatorului.
- Dupa modificari: ruleaza `tests/test_scena.py` si actualizeaza
  `EXPLICATIE.md` daca s-a schimbat comportamentul.

## Licenta

GNU AGPL v3 (`LICENSE.txt`). Codul adaugat intra sub aceeasi licenta.
