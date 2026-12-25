# Blood 0.0.22 issues

## `fail .NotFound` is refused for `std.NotFound`

The bundled skill and language guide give `fail .NotFound` as the form to write.

```blood
namespace r

pub fn f(x: u64) -> u64 fails { std.NotFound } {
    if x == 0 { fail .NotFound }
    x
}

pub fn main() {
    let _ = f(1) ?? 0
}
```

`blood check` answers `unsupported_type`: `.NotFound` is not a variant of any type in this function's `fails`
row. Workaround: `fail std.NotFound {}` (used in `src/hex.blood`).
