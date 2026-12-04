# Sistem solar animat in Blender - explicatia solutiei

Fisier: `solar_system.py`. Testat cu Blender 5.3. Scriptul are ramuri de
compatibilitate si pentru Blender 4.x, dar acolo nu a fost rulat.

![Inainte si dupa](imagini/comparatie.jpg)

## 1. Problema

Vrem o animatie care sa se repete in bucla: Soarele in centru, Mercur, Venus,
Pamantul (cu Luna) si Marte, fiecare rotindu-se in jurul Soarelui si in jurul
propriei axe. Animatia are 250 de cadre (24 cadre/s, adica ~10 secunde) si
trebuie sa se repete fara nicio saritura vizibila.

Problemele de rezolvat sunt:

1. **Scara.** Sistemul solar real nu incape pe ecran (Soarele are 109 raze
   terestre, Marte este la ~36 000 de raze terestre). Trebuie sa alegem
   marimi si distante care arata bine, dar raman fidele realitatii.
2. **Timpul.** Perioadele reale (88 de zile pentru Mercur, 687 pentru Marte)
   trebuie comprimate in 250 de cadre, iar bucla trebuie sa fie perfecta.
3. **Miscarea compusa.** O planeta se misca pe orbita, se roteste in jurul
   axei proprii, iar axa este inclinata. Luna se misca in jurul Pamantului,
   care la randul lui se misca in jurul Soarelui.
4. **Aspectul.** Materiale procedurale (fara imagini externe), cer instelat,
   lumina care vine din Soare.

## 2. Cum se ruleaza

* In Blender: tab-ul **Scripting** -> **Open** -> `solar_system.py` -> **Run Script**
  (sau Alt+P). Apoi Space porneste animatia, iar F12 randeaza cadrul curent.
* Din linia de comanda, de exemplu pentru randarea animatiei:

  ```
  blender --background --python solar_system.py --render-anim
  ```

**Atentie:** scriptul sterge tot continutul fisierului deschis si
reconstruieste scena. Poate fi rulat de oricate ori, iar rezultatul este
acelasi.

Dupa rulare, in consola (Window -> Toggle System Console pe Windows) apare
un tabel cu toate valorile calculate:

```
corp      distanta      raza       orbite      rotatii
Sun           0.00      2.00            -  27.1 ->   1
Mercury       5.48      0.37   7.8 ->   8  11.7 ->  12
Venus         8.51      0.63   3.1 ->   3  -2.8 ->  -3
Earth        11.00      0.65   1.9 ->   2 689.0 ->  12
Moon          1.30      0.30  25.1 ->  10     sincrona
Mars         15.72      0.45   1.0 ->   1 669.6 ->  12
```

Coloanele "orbite" si "rotatii" arata `valoarea reala -> valoarea folosita`.
Distanta Lunii este masurata fata de Pamant.

## 3. Ideea principala: datele reale trecute prin formule

Scriptul original avea numere alese de mana pentru fiecare planeta (de
exemplu "Mercur face 6 orbite, Venus 4"). Ele nu se puteau verifica si nu
corespundeau realitatii: Venus facea 4 orbite fata de 1 a lui Marte, desi
in realitate face 3.

Acum fiecare planeta are **datele reale** (NASA Planetary Fact Sheet), iar
valorile din scena se obtin cu cateva formule:

| Marime | Formula | De ce |
|---|---|---|
| distanta | `2.0 + 9.0 * UA` | liniara: ordinea si proportiile intre orbite se pastreaza; `2.0` impinge orbitele in afara Soarelui |
| raza | `0.65 * (raza / raza_Pamant) ** 0.6` | exponentul `< 1` comprima diferentele, ca Mercur si Luna sa ramana vizibile, dar ordinea marimilor ramane cea reala |
| orbite in bucla | `round(687 / perioada_orbitala)` | bucla dureaza un an martian, deci Marte face exact o orbita |
| rotatii in bucla | `round(687 / perioada_rotatie)`, limitat la 12 | valorile reale (689 de rotatii pentru Pamant) ar fi prea rapide pentru ochi |

Parametrii formulelor (`AU_TO_UNITS`, `RADIUS_EXPONENT`, `LOOP_DAYS`,
`MAX_SPIN_REVS` etc.) sunt constante la inceputul scriptului, fiecare cu un
comentariu.

Din formule rezulta automat cateva lucruri adevarate fizic, fara cod special:

* **Venus se roteste invers** (retrograd): perioada ei de rotatie este
  negativa (-243 de zile), deci si numarul de rotatii este negativ (-3).
* **Rezonanta 3:2 a lui Mercur**: Mercur face 3 rotatii la fiecare 2 orbite.
  In scena face 12 rotatii la 8 orbite, adica tot 3:2.

## 4. Bucla perfecta

Ca animatia sa se repete fara saritura, cadrul de dupa ultimul cadru
(251) trebuie sa arate identic cu primul (1). Asta se obtine prin trei
reguli:

1. **Numar intreg de rotatii.** Un unghi de `n * 360` grade, cu `n` intreg,
   inseamna aceeasi pozitie ca la 0 grade. De aceea `loop_revs()` rotunjeste
   (7.81 orbite -> 8). Cu 7.81, Mercur ar fi la final in alt loc decat la
   inceput si s-ar vedea un salt.
2. **Ultima cheie la cadrul 251** (`LOOP_END_KEY = FRAME_END + 1`), nu la
   250. Daca ar fi la 250, cadrul 250 si cadrul 1 ar fi identice si s-ar
   vedea aceeasi imagine de doua ori la trecerea prin bucla (o mica oprire).
3. **Interpolare liniara.** Interpolarea implicita din Blender (Bezier)
   accelereaza la inceput si franeaza la final, deci planetele ar "frana" la
   fiecare capat de bucla. Cu interpolare liniara viteza unghiulara este
   constanta. Interpolarea se seteaza direct pe chei (`force_linear`), fara
   sa fie modificate preferintele utilizatorului.

## 5. Ierarhia de obiecte (transformari compuse)

In Blender, matricea finala a unui obiect este produsul matricilor
parintilor sai: `M = M_parinte * M_copil`. Folosim asta ca sa compunem
miscarile din obiecte simple, fiecare cu o singura animatie:

```
Earth_Pivot         in origine, rotatie Z: +2 ture        -> orbita
  Earth_Anchor      la x = 11.0, rotatie Z: -2 ture       -> anuleaza rotatia orbitei
    Earth           inclinat 23.44 grade, rotatie Z: 12   -> rotatia proprie
    Moon_Pivot      rotatie Z: 10 ture                    -> orbita Lunii
      Moon          la x = 1.3, fara rotatie proprie
    Moon_Orbit      inelul orbitei Lunii
```

### De ce exista "ancora" (`_Anchor`)

Pivotul rotit cu unghiul `t` duce planeta pe cerc, dar o si roteste cu `t`.
Fara ancora, axa inclinata a Pamantului s-ar roti odata cu orbita, ceea ce
este gresit: in realitate axa ramane mereu orientata spre aceeasi directie
din spatiu (de aceea exista anotimpuri).

Ancora este pusa la distanta `d` si roteste cu `-t`:

```
R(t) * T(d) * R(-t)  =  o translatie pura
```

Ancora se plimba pe cerc, dar orientarea ei ramane mereu aceeasi.

### Inclinarea axei si ordinea rotatiilor

Planeta are doua rotatii: inclinarea (fixa, in jurul lui X) si rotatia
proprie (animata, in jurul lui Z). Ordinea lor conteaza:

* modul implicit `XYZ` calculeaza `Rz * Rx`: intai inclina, apoi roteste in
  jurul axei Z a parintelui, deci axa inclinata s-ar invarti (gresit);
* modul `ZYX` calculeaza `Rx * Rz`: intai roteste planeta in jurul axei ei,
  apoi inclina acea axa (corect). Il seteaza `set_axial_tilt()`.

### Luna in rotatie sincrona

Luna arata Pamantului mereu aceeasi fata. In scena, asta rezulta din
ierarhie: Luna este copilul pivotului ei, care se roteste. Luna se roteste
deci odata cu pivotul, o data pe orbita, fara nicio animatie proprie.

## 6. Geometria

* **Sfere**: create cu `bmesh.ops.create_uvsphere` (64 x 32 segmente),
  cu umbrire neteda.
* **Orbitele**: tor subtire construit din ecuatia parametrica:

  ```
  x = (R + r*cos v) * cos u
  y = (R + r*cos v) * sin u
  z =  r * sin v
  ```

  `R` este raza orbitei, `r` grosimea tubului, `u` unghiul de-a lungul
  orbitei, `v` unghiul in jurul tubului. Varfurile sunt generate pe o
  grila (u, v), iar fiecare celula devine un patrulater.

Obiectele se creeaza prin `bpy.data`, nu prin operatori `bpy.ops`.
Operatorii depind de contextul interfetei (obiectul activ, modul de
editare), deci pot da erori cand scriptul ruleaza din alt context.

## 7. Materiale (toate procedurale)

* **Planete**: textura de zgomot 3D -> rampa de culori -> Principled BSDF.
  Acelasi zgomot este folosit ca inaltime pentru nodul Bump, deci culoarea
  si relieful se potrivesc.
* **Calote polare** (Pamant, Marte): coordonata `Generated` a sferei are Z
  de la 0 (polul sud) la 1 (polul nord), pe axa proprie a planetei.
  `|Z - 0.5| * 2` este sinusul latitudinii: 0 la ecuator, 1 la poli. Peste
  un prag apare gheata, iar zgomotul adunat face marginea neregulata.
  Calotele urmeaza axa inclinata, deci fac inclinarea vizibila.
* **Soare**: material emisiv. Intensitatea este 2. Scriptul original folosea
  10, valoare la care fiecare pixel se satura in alb si textura disparea.
  Marginea discului este mai intunecata ("limb darkening", ca la Soarele
  real), cu nodul Layer Weight -> Facing:
  `intensitate = 2 * (1 - 0.6 * facing)`.
* **Cer**: textura Voronoi pune exact un punct aleator in fiecare celula.
  Distanta pana la punct da discul stelei, iar culoarea aleatoare a celulei
  ridicata la puterea 4 da luminozitatea. Rezultatul: multe stele slabe si
  putine stralucitoare. Varianta veche (varfurile unui zgomot) acoperea
  ecranul cu pete.

## 8. Lumina si umbre

O lumina punctiforma (8000 W) se afla in centrul Soarelui. Intensitatea
scade cu patratul distantei, deci Mercur este mai luminat decat Marte, ca
in realitate. Sfera Soarelui si inelele orbitelor nu arunca umbre, altfel
sfera ar bloca lumina din interiorul ei. Pentru asta se seteaza
`visible_shadow` (Cycles si EEVEE din 4.2+), plus `shadow_method` pe
material pentru EEVEE-ul vechi din 4.0 / 4.1.

## 9. Camera

Pozitia camerei se calculeaza din raza orbitei exterioare (3.3 x raza,
privire de sus la 40 de grade). Daca se schimba scara distantelor, camera
se ajusteaza singura si toate orbitele raman in cadru.

## 10. Siguranta

* `validate_layout()` ruleaza **inainte** de stergerea scenei si verifica
  doua lucruri: inelele ocupate de orbite (planeta plus eventuala luna) nu
  se suprapun, iar Luna nu intra in planeta. Daca un parametru este gresit,
  scriptul se opreste cu un mesaj clar, iar fisierul ramane neatins. Exemplu:

  ```
  ValueError: Configuratie invalida:
    - Earth (de la 3.90) se suprapune cu Venus (pana la 4.80)
  ```

* `clear_scene()` dezleaga intai world-ul de scena, apoi sterge repetat
  blocurile fara utilizatori. Scriptul original lasa la fiecare rulare inca
  un world (`Starfield_World.001`, `.002`, ...).

## 11. Ce s-a schimbat fata de scriptul original

| Problema in original | Rezolvare |
|---|---|
| numere alese de mana, neverificabile | date reale + formule documentate, tabel afisat in consola |
| Venus facea 4 orbite (real ~3) | 3 orbite, calculat |
| Venus se rotea in sensul gresit | rotatie retrograda (din perioada negativa) |
| fara inclinarea axelor | Pamant 23.44, Marte 25.19 grade, axa fixa in spatiu (ancora) |
| Luna facea 12 orbite, nu 10 (mostenea rotatia orbitei Pamantului) | pivotul Lunii este sub ancora, deci face exact 10 |
| cer cu aspect de "purici" | stele punctiforme Voronoi |
| Soarele era un disc alb saturat | textura vizibila + limb darkening |
| un world nou la fiecare rulare | curatare corecta |
| avertismente `use_nodes` in Blender 5 | `enable_nodes()` dupa versiune |
| preferintele utilizatorului erau modificate temporar | interpolarea se seteaza doar pe chei |
| geometrie prin `bpy.ops` (dependenta de context) | `bmesh` si ecuatia parametrica a torului |
| o configuratie gresita stergea totusi scena | validare inainte de stergere |
| umbra Soarelui ramanea activa in EEVEE 4.0/4.1 | `shadow_method = "NONE"` |

## 12. Cum a fost verificat

Scriptul a fost rulat in Blender 5.3 (modulul `bpy`). Verificarile:

* rulat de doua ori la rand: un singur world, numar constant de obiecte;
* bucla: matricile tuturor obiectelor la cadrul 1 si la cadrul 251 difera
  cu cel mult 1e-5;
* viteza constanta: unghiul creste cu exact aceeasi valoare la fiecare 50
  de cadre;
* inclinarea: axa Pamantului face 23.44 de grade cu verticala, iar directia
  ei variaza cu mai putin de 1e-6 pe toata bucla;
* Luna face exact 10 orbite in jurul Pamantului si arata mereu aceeasi fata;
* niciun corp nu intra in altul in niciun cadru (distanta minima intre
  suprafete: 0.35 unitati);
* o configuratie gresita este respinsa, iar scena initiala ramane intacta;
* cadre randate cu Cycles pentru verificarea vizuala.

## 13. Simplificari si limitari

* Orbitele sunt cercuri; orbitele reale sunt elipse (Mercur are cea mai
  mare excentricitate, 0.21).
* Toate orbitele sunt in acelasi plan; in realitate sunt inclinate cu cateva
  grade (orbita Lunii cu ~5 grade).
* Distantele si razele nu sunt la aceeasi scara; ordinea si proportiile
  sunt pastrate, valorile absolute nu.
* Numarul de orbite este rotunjit la intreg, deci raportul dintre perioade
  este aproximativ (Pamantul face 2 orbite in loc de 1.88).
* Rotatiile proprii ale Pamantului si lui Marte sunt limitate la 12.
* Ramurile pentru Blender 4.x (motorul `BLENDER_EEVEE_NEXT`, bloom,
  `shadow_method`, `use_nodes`) sunt scrise dupa documentatie, dar au fost
  testate doar pe Blender 5.3.
