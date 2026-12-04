# laborator1

[![CI](https://github.com/florescu-theodor-n4h/laborator1/actions/workflows/ci.yml/badge.svg)](https://github.com/florescu-theodor-n4h/laborator1/actions/workflows/ci.yml)

Laboratorul 1 de Grafica pe Calculator (GPC): exercitii de baza in C# si un
sistem solar animat, generat procedural in Blender cu Python.

![Sistemul solar randat in Blender](SistemSolarBlender/imagini/comparatie.jpg)

## Continut

| Folder | Descriere |
|---|---|
| [`ProiectLaboratorGPC1/`](ProiectLaboratorGPC1) | exercitii C#: conversii intre tipuri, `decimal`, afisare formatata, enumeratii, tablouri, parametri `ref`/`out`, clase |
| [`SistemSolarBlender/`](SistemSolarBlender) | script Blender: Soarele, Mercur, Venus, Pamantul cu Luna si Marte, animati in bucla perfecta pe 250 de cadre |

Scriptul Blender porneste de la date astronomice reale (distante, raze,
perioade, inclinarea axelor) si le transforma in valori de scena prin
formule simple. Explicatia completa este in
[`SistemSolarBlender/EXPLICATIE.md`](SistemSolarBlender/EXPLICATIE.md).

## Cerinte

- [.NET SDK](https://dotnet.microsoft.com/download) 7 sau mai nou, sau
  Visual Studio 2022
- [Blender](https://www.blender.org/download/) 4.x sau 5.x (testat pe 5.3)

## Cum se ruleaza

### Exercitiile C#

Din Visual Studio: deschide `laborator1.sln` si apasa F5. Din linia de comanda:

```bash
dotnet run --project ProiectLaboratorGPC1
```

### Sistemul solar in Blender

1. Deschide Blender, apoi tab-ul **Scripting**.
2. **Open** -> `SistemSolarBlender/solar_system.py` -> **Run Script**.
3. Space porneste animatia, iar F12 randeaza cadrul curent.

Scriptul sterge scena deschisa si o reconstruieste de la zero. Randarea
intregii animatii din linia de comanda:

```bash
blender --background --python SistemSolarBlender/solar_system.py --render-anim
```

## Teste

Scriptul Blender are un test automat care ruleaza fara interfata grafica.
Testul verifica trei lucruri: scriptul poate fi rulat repetat, bucla se
inchide perfect si corpurile nu se ciocnesc.

```bash
pip install bpy==5.3.0   # Blender ca modul Python, necesita Python 3.13
python SistemSolarBlender/tests/test_scena.py
```

CI (GitHub Actions) ruleaza automat compilarea C# si acest test la fiecare
pull request.

## Contributii

- Comentariile, documentatia si mesajele de commit sunt in limba romana,
  fara diacritice.
- Fiecare commit face un singur lucru si lasa proiectul functional.
- Sablonul de pull request contine lista de verificare.

Regulile pentru agentii AI (Claude Code, Copilot etc.) sunt in
[`AGENTS.md`](AGENTS.md).

## Licenta

[GNU AGPL v3](LICENSE.txt)
