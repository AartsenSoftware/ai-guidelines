# CSS reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## CSS-TOOL-002

```css
.header {
  background-color: blue;
  color: white;
  margin: 0;
  padding: 10px;
}

.header__nav-item--active {
  font-weight: bold;
}
```

## CSS-TOOL-003

```json
{
  "extends": "stylelint-config-standard",
  "rules": {
    "max-nesting-depth": 3,
    "selector-max-id": 0,
    "declaration-block-no-duplicate-properties": true
  }
}
```

## CSS-NAME-001

```css
.card { }
.card__title { }
.card--featured { }
.card__button--primary { }
```

## CSS-STRUCT-001

```text
styles/
├── base/
│   ├── reset.css
│   ├── variables.css
│   └── typography.css
├── components/
│   ├── button.css
│   ├── card.css
│   └── navigation.css
├── layouts/
│   ├── grid.css
│   └── container.css
└── main.css
```

## CSS-STRUCT-005

```css
.nav-link { }
.nav-item > .nav-link { }
input[type="text"] { }
```

## CSS-STRUCT-010

```css
.container {
  display: grid;
  gap: 1rem;
  padding: 1rem;
}

@media (min-width: 768px) {
  .container {
    grid-template-columns: repeat(2, 1fr);
  }
}
```

## CSS-STRUCT-013

```css
.container {
  font-size: clamp(1rem, 2.5vw, 1.5rem);
  padding: 1rem;
  width: 90%;
}

@media (min-width: 768px) {
  .container {
    padding: 2rem;
    width: 85%;
  }
}
```

## CSS-STRUCT-014

```css
:root {
  --color-primary: #3b82f6;
  --color-error: #ef4444;
  --spacing-md: 1rem;
  --spacing-lg: 2rem;
  --border-radius: 0.375rem;
  --transition-speed: 200ms;
}

.button {
  background-color: var(--color-primary);
  padding: var(--spacing-sm) var(--spacing-md);
  transition: background-color var(--transition-speed);
}

.card {
  --card-padding: var(--spacing-md);
  padding: var(--card-padding);
}
```

## CSS-STRUCT-018

```css
:root {
  --font-family-sans: 'Inter', system-ui, sans-serif;
  --font-family-mono: 'Fira Code', monospace;
}

body {
  font-family: var(--font-family-sans);
  font-size: 1rem;
  line-height: 1.6;
}

h1 { font-size: 2.5rem; line-height: 1.2; }
h2 { font-size: 2rem; line-height: 1.2; }

@font-face {
  font-display: swap;
  font-family: 'Inter';
  src: url('/fonts/inter-regular.woff2') format('woff2');
}
```

## CSS-STRUCT-019

```css
.button {
  background-color: var(--color-primary);
  color: white;
}

.button:hover {
  background-color: color-mix(in srgb, var(--color-primary) 80%, black);
}
```

## CSS-STRUCT-022

```css
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}

button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

@media (prefers-contrast: high) {
  .button {
    border: 2px solid currentColor;
  }
}
```

## CSS-STRUCT-025

```css
.card-container {
  container-type: inline-size;
}

@container (min-width: 400px) {
  .card {
    grid-template-columns: 1fr 2fr;
  }
}
```

## CSS-STRUCT-026

```css
.card {
  padding: 1rem;

  & .card__title {
    font-size: 1.5rem;
  }

  &:hover {
    box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
  }
}
```

## CSS-STRUCT-027

```css
@layer reset, base, components, utilities;

@layer reset {
  * { margin: 0; padding: 0; }
}

@layer components {
  .button { padding: 0.5rem 1rem; }
}
```

## CSS-PERF-002

```css
.box {
  margin: 10px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.animated {
  transition: transform 0.3s, opacity 0.3s;
}

@keyframes slideIn {
  from { opacity: 0; transform: translateY(-20px); }
  to { opacity: 1; transform: translateY(0); }
}
```
