# AXOM LANG v1.2.0 — Backend HTTP Server & Stdlib Reference

Is guide mein AXOM LANG ka built-in HTTP backend server (`axom/stdlib/http_server.py`, `axom/parser.py`, `axom/interpreter.py`) aur **saare stdlib modules** (`axom/stdlib/builtins_std.py`) 100% source-verified documented hain.

---

## 1. Backend HTTP Routes (`server` / `seva`)

Aap `.ax` file mein directly HTTP REST endpoints define kar sakte hain. Route block `server` ya Hinglish alias `seva` se start hota hai.

### Supported HTTP Methods & Aliases

| HTTP Method | English | Hinglish Alias |
|---|---|---|
| `GET` | `get` | `laao` |
| `POST` | `post` | `bhejoData` |
| `PUT` | `put` | `badlo` |
| `DELETE` | `delete` | `hatao` |

*(Method names case-insensitive match hote hain parser mein.)*

### Dynamic Path Parameters

Route path mein `:param` syntax use hota hai, jaise `"/api/users/:id"`. Matched value `req.params.id` mein mil jaati hai.

### Complete Backend Example

```axom
seva "/api/hello" {
    laao(req) {
        bhejo json({
            "message": "Namaste AXOM Backend!",
            "method": req.method,
            "query": req.query
        })
    }
}

server "/api/users/:id" {
    get(req) {
        bhejo json({ "userId": req.params.id })
    }

    post(req) {
        bhejo json({ "created": req.body })
    }

    put(req) {
        bhejo json({ "updated": req.params.id, "data": req.body })
    }

    delete(req) {
        bhejo json({ "deleted": req.params.id })
    }
}

dikhao("Starting server on http://127.0.0.1:8080")
sevaChalaao(8080)
```

---

## 2. `req` Object Properties

Har route handler ko ek `req` dict pass hota hai (`axom/stdlib/http_server.py`):
Request body ki maximum accepted size 8 MiB hai; isse badi request `413` return karti hai. Invalid `Content-Length` par `400` return hota hai.

| Field | Type | Description |
|---|---|---|
| `req.path` | `string` | Request URL path (e.g. `"/api/users/42"`) |
| `req.method` | `string` | HTTP method (`"GET"`, `"POST"`, `"PUT"`, `"DELETE"`) |
| `req.query` | `map` | Parsed query string (`?a=1&b=2` → `{"a": "1", "b": "2"}`; repeated keys list ban jaate hain) |
| `req.params` | `map` | Dynamic route parameters (e.g. `{"id": "42"}`) |
| `req.body` | `any` | Request body. Agar `Content-Type` mein `application/json` ho to automatically JSON parse hota hai; invalid JSON hone par raw string fallback karta hai |
| `req.headers` | `map` | Request HTTP headers dictionary |

---

## 3. Response Helpers & Server Start

### `json(data)`

Data ko explicit JSON response (`Content-Type: application/json; charset=utf-8`, HTTP 200) ke roop mein bhejta hai. Normal dict/list return karne par bhi HTTP server JSON mein serialize karta hai; string return karne par `text/plain; charset=utf-8`.

- Route match na hone par: HTTP `404` with `{"error": "Not Found", "path": "<req_path>"}`
- Handler exception aane par: HTTP `500` with `{"error": "<message>"}`

### `serverStart(port, background)` / `sevaChalaao(port, background)`

| Argument | Default | Description |
|---|---|---|
| `port` | `8080` | Server port number (`127.0.0.1:<port>`) |
| `background` | `galat` (`false`) | `sahi` dene par daemon thread mein start hota hai (testing/embedding ke liye useful) |

---

## 4. Standard Library Modules (`axom/stdlib/builtins_std.py`)

AXOM mein 5 built-in stdlib modules hain — har ek English aur Hinglish dono naam se accessible hai.

| English Module | Hinglish Alias | Purpose |
|---|---|---|
| `math` | `ganit` | Math constants & functions |
| `file` | `fayal` | File read / write / exists / delete |
| `date` | `samay` | UTC timestamps & date formatting |
| `crypto` | `gupt` | SHA-256 hashing, UUID v4, Base64 encode/decode |
| `env` | `mahaul` | Environment variables read |

---

### 4.1 `math` / `ganit`

| Member | Signature | Description |
|---|---|---|
| `PI` | constant | `math.pi` (`3.141592653589793`) |
| `E` | constant | `math.e` (`2.718281828459045`) |
| `sqrt` | `sqrt(x)` | Square root of `x` |
| `pow` | `pow(x, y)` | `x` raised to power `y` |
| `abs` | `abs(x)` | Absolute value |
| `min` | `min(...xs)` | Minimum value |
| `max` | `max(...xs)` | Maximum value |
| `floor` | `floor(x)` | Round down to nearest integer |
| `ceil` | `ceil(x)` | Round up to nearest integer |

```axom
dikhao(ganit.PI)
dikhao(ganit.sqrt(16))      // 4.0
dikhao(math.pow(2, 8))      // 256.0
dikhao(ganit.max(4, 9, 2))  // 9
```

---

### 4.2 `file` / `fayal`

| Function | Hinglish Alias | Signature | Returns | Description |
|---|---|---|---|---|
| `read` | `padho` | `read(path)` | `string` | File ko UTF-8 text ke roop mein padhta hai |
| `write` | `likho` | `write(path, data)` | `bool` (`sahi`) | Parent dirs banaakar UTF-8 text likhta hai |
| `exists` | `haiKya` | `exists(path)` | `bool` | Path exist karta hai ya nahi |
| `delete` | `hatao` | `delete(path)` | `bool` | File exist kare to delete karke `sahi`, warna `galat` |

```axom
fayal.likho("data/note.txt", "Namaste AXOM!")
agar fayal.haiKya("data/note.txt") {
    dikhao(fayal.padho("data/note.txt"))
}
fayal.hatao("data/note.txt")
```

---

### 4.3 `date` / `samay`

| Function | Hinglish Alias | Signature | Returns | Description |
|---|---|---|---|---|
| `now` | `abhi` | `now()` | `string` | Current UTC time in ISO-8601 format |
| `timestamp` | — | `timestamp()` | `number` | Current Unix timestamp in milliseconds |
| `formatDate` | — | `formatDate(ms)` | `string` | Millisecond timestamp ko UTC `"YYYY-MM-DD HH:MM:SS"` format mein badalta hai |

```axom
dikhao(samay.abhi())
pakdo ts = samay.timestamp()
dikhao(samay.formatDate(ts))
```

---

### 4.4 `crypto` / `gupt`

| Function | Signature | Returns | Description |
|---|---|---|---|
| `sha256` | `sha256(txt)` | `string` | UTF-8 string ka lowercase hex SHA-256 hash |
| `uuid` | `uuid()` | `string` | Random UUID v4 string |
| `base64Encode` | `base64Encode(txt)` | `string` | UTF-8 string ko Base64 ASCII string mein encode karta hai |
| `base64Decode` | `base64Decode(txt)` | `string` | Base64 ASCII string ko wapas UTF-8 string mein decode karta hai |

```axom
dikhao(gupt.sha256("hello"))
dikhao(gupt.uuid())
pakdo enc = crypto.base64Encode("AXOM")
dikhao(crypto.base64Decode(enc))  // AXOM
```

---

### 4.5 `env` / `mahaul`

| Function | Signature | Returns | Description |
|---|---|---|---|
| `get` | `get(key, default=khali)` | `string` / `null` | Environment variable value return karta hai; missing hone par `default` (default: `None` / `khali`) |

```axom
pakdo port = mahaul.get("PORT", "8080")
dikhao("Port: " + port)
```
