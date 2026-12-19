# AXOM LANG v1.0.0 — Language Guide

Yeh guide AXOM LANG ke core language features cover karti hai — saare keywords direct `axom/lexer.py` aur type aliases `axom/semantic/types.py` se verified hain.

---

## 1. Comments

```axom
// Single-line comment

/*
   Multi-line
   block comment
*/
```

---

## 2. Variables, Literals & Operators

Variables declare karne ke liye `pakdo` keyword use hota hai.

```axom
pakdo naam = "Aarav"
pakdo umar = 22
pakdo rating = 4.8
pakdo active = sahi
pakdo blocked = galat
pakdo emptyVal = khali
```

### Core Keywords & Literals Table

| Keyword | Alias | Meaning |
|---|---|---|
| `pakdo` | — | Variable declaration |
| `sahi` | — | Boolean `true` |
| `galat` | — | Boolean `false` |
| `khali` | — | `null` / empty value |
| `and` / `or` / `not` | — | Logical operators |
| `dikhao(...)` | — | Print output to terminal |
| `agar` / `warna` | — | `if` / `else` |
| `jabtak` | — | `while` loop |
| `har x mein list` | — | `for x in list` loop |
| `kaam` | — | Function declaration |
| `bhejo` | — | `return` statement |
| `dhancha` | — | Class declaration |
| `naya` | — | New class instance (`naya ClassName(...)`) |
| `yeh` | — | `this` / `self` inside class |
| `koshish` / `pakdo_error` | — | `try` / `catch` error handling |
| `lao` | — | File/module import |
| `export` | `bhejoBahar` | Export symbol from module |
| `as` | `naamSe` | Module namespace alias |
| `afterDelay` | `thodiDerBaad` | Run block after delay |
| `every` | `harBar` | Run block on interval |
| `fetchData` | `mangaao` | Fetch GET data |
| `postData` | `dataBhejo` | Send POST data |

### Operators

- Arithmetic: `+`, `-`, `*`, `/`, `%`
- Comparison: `==`, `!=`, `>`, `<`, `>=`, `<=`
- Logical: `and`, `or`, `not`
- Arrow: `=>`

---

## 3. Optional Static Types & Generics

AXOM LANG mein types optional hain (`axom/semantic/types.py`). Aap Hinglish ya English — dono type names use kar sakte hain.

### Type Aliases Table

| Canonical Type | Hinglish Alias | English Aliases | Example |
|---|---|---|---|
| `number` | `ank` | `number`, `int`, `float` | `pakdo count: ank = 10` |
| `text` | `shabd` | `text`, `string`, `str` | `pakdo title: shabd = "Namaste"` |
| `boolean` | `tark` | `boolean`, `bool` | `pakdo ok: tark = sahi` |
| `list` | `suchi` | `list` | `pakdo nums: suchi<ank> = [1, 2, 3]` |
| `map` | `naksha` | `map` | `pakdo scores: naksha<shabd, ank> = {"ram": 95}` |
| `void` | `khaali` | `void` | `kaam logMsg(m: shabd): khaali` |
| `any` | `kuchbhi` | `any` | `pakdo data: kuchbhi = khali` |
| `null` | — | `null`, `none` | `pakdo opt: null = khali` |

### Generics Example

```axom
pakdo marks: suchi<ank> = [88, 92, 79]
pakdo names: list<text> = ["Asha", "Kabir"]
pakdo userScores: naksha<shabd, ank> = { "Asha": 95, "Kabir": 89 }

kaam total(items: suchi<ank>): ank {
    pakdo sum: ank = 0
    har n mein items {
        sum = sum + n
    }
    bhejo sum
}

dikhao(total(marks))
```

> **Note:** Nested generics jaise `naksha<shabd, suchi<ank>>` bhi parser aur type checker mein fully supported hain.

---

## 4. Conditions (`agar` / `warna`)

```axom
pakdo score = 78

agar score >= 90 {
    dikhao("Grade A+")
} warna agar score >= 75 {
    dikhao("Grade A")
} warna {
    dikhao("Aur mehnat karo!")
}
```

---

## 5. Loops (`jabtak`, `har ... mein`)

### While Loop (`jabtak`)

```axom
pakdo i = 1
jabtak i <= 5 {
    dikhao("Step: " + i)
    i = i + 1
}
```

### For-In Loop (`har ... mein`)

```axom
pakdo fruits = ["Aam", "Kela", "Seb"]
har fruit mein fruits {
    dikhao(fruit)
}
```

---

## 6. Functions (`kaam`, `bhejo`)

```axom
kaam greet(naam: shabd): shabd {
    bhejo "Namaste, " + naam + "!"
}

dikhao(greet("Duniya"))
```

---

## 7. Classes (`dhancha`, `naya`, `yeh`)

```axom
dhancha Insaan {
    kaam shuru(naam, umar) {
        yeh.naam = naam
        yeh.umar = umar
    }

    kaam parichay() {
        bhejo yeh.naam + " (" + yeh.umar + " saal)"
    }
}

pakdo p = naya Insaan("Rohan", 25)
dikhao(p.parichay())
```

---

## 8. Error Handling (`koshish` / `pakdo_error`)

```axom
koshish {
    pakdo x = 10 / 0
    dikhao(x)
} pakdo_error err {
    dikhao("Error aaya: " + err)
}
```

---

## 9. Modules, Exports & Aliases

AXOM LANG teen tarah ke imports support karta hai (`axom/project.py`):

1. **Relative file import:** `lao "./helpers.ax"`
2. **Bare module resolution:** `lao "math"` (searches `<current>/math.ax` -> `<root>/math.ax` -> `<root>/dimag/math.ax` -> `axom_modules/math/index.ax`)
3. **Namespaced module import with alias:** `lao "./utils.ax" as utils` ya `lao "./utils.ax" naamSe utils`

Circular imports automatically detect hokar safely skip ho jaate hain (warning ke saath).

### Exporting from a module (`utils.ax`)

```axom
kaam add(a: ank, b: ank): ank {
    bhejo a + b
}

kaam secretHelper() {
    bhejo 42
}

export add
// ya Hinglish alias:
// bhejoBahar add
```

### Importing with alias (`main.ax`)

```axom
lao "./utils.ax" naamSe u
dikhao(u.add(10, 20))
```

> **Note:** Agar module mein koi explicit `export`/`bhejoBahar` statement nahi hai, to uske saare top-level `kaam`, `pakdo`, aur `dhancha` automatically export maan liye jaate hain.
