# HTML reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## HTML-TOOL-002

```html
<div class="container">
  <p>Text <span>inline</span></p>
  <img src="image.jpg" alt="Description">
</div>
```

## HTML-STRUCT-001

```html
<header>
  <nav>
    <ul>
      <li><a href="/">Home</a></li>
      <li><a href="/about">About</a></li>
    </ul>
  </nav>
</header>
```

## HTML-STRUCT-005

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Page Title</title>
</head>
<body>
  <main>Content</main>
</body>
</html>
```

## HTML-STRUCT-010

```html
<button type="submit">Submit</button>

<label for="email">Email</label>
<input type="email" id="email" name="email" required aria-describedby="email-help">
<span id="email-help">We'll never share your email</span>

<img src="logo.png" alt="Company logo">
<img src="pattern.png" alt="">
```

## HTML-STRUCT-012

```html
<a href="/article">Read the full article</a>
<a href="https://example.com" target="_blank" rel="noopener noreferrer">Visit Example</a>
<button type="button">Save Changes</button>
```

## HTML-STRUCT-015

```html
<form action="/submit" method="POST">
  <fieldset>
    <legend>Personal Information</legend>

    <label for="email">Email</label>
    <input type="email" id="email" name="email" required autocomplete="email">

    <label for="phone">Phone</label>
    <input type="tel" id="phone" name="phone" pattern="[0-9]{3}-[0-9]{3}-[0-9]{4}" autocomplete="tel">
  </fieldset>

  <button type="submit">Submit</button>
</form>
```

## HTML-STRUCT-022

```html
<head>
  <meta name="description" content="Page description (150-160 chars)">
  <link rel="canonical" href="https://example.com/page">
  <meta property="og:title" content="Page Title">
  <meta property="og:description" content="Description for social sharing">
  <meta property="og:image" content="https://example.com/image.jpg">
  <meta property="og:type" content="website">
  <script type="application/ld+json">
    {"@context":"https://schema.org","@type":"Article","headline":"Title"}
  </script>
</head>
```

## HTML-SEC-002

```html
<head>
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'">
</head>
```

## HTML-PERF-001

```html
<head>
  <link rel="stylesheet" href="/styles/main.css">
  <link rel="preload" href="/fonts/main.woff2" as="font" type="font/woff2" crossorigin>
</head>
<body>
  <img src="hero.webp" alt="Hero image">
  <img src="gallery.webp" alt="Gallery" loading="lazy">
  <script src="/scripts/main.js" defer></script>
</body>
```
