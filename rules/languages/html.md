---
id: HTML
dimension: language
title: HTML
globs: ["**/*.html", "**/*.htm"]
no-additions: [NAME, TYPE, ERR, DEP, DOC, CONC]
---

# HTML

## Tooling and formatting

- **HTML-TOOL-001** (should): Indent consistently with 2 or 4 spaces.
- **HTML-TOOL-002** (should): Put one element per line, except inline elements.
  [Example](../reference/languages/html.md#html-tool-002)
- **HTML-TOOL-003** (should): Write element and attribute names in lowercase.
- **HTML-TOOL-004** (should): Put all attribute values in double quotes.

## Structure and idioms

- **HTML-STRUCT-001** (should): Use semantic elements such as `<article>`, `<section>`, `<nav>`, `<header>`, `<footer>`, `<main>` and `<aside>` instead of nested `<div>` elements.
  [Example](../reference/languages/html.md#html-struct-001)
- **HTML-STRUCT-002** (should): Start headings with `<h1>` and descend in sequential order (`h1`, `h2`, `h3`) without gaps.
- **HTML-STRUCT-003** (should): Mark up lists with `<ul>`, `<ol>` and `<li>`, not with `<div>`.
- **HTML-STRUCT-004** (must): Use tables for tabular data only; never use them for layout, use CSS Grid or Flexbox instead.
- **HTML-STRUCT-005** (should): Start every document with `<!DOCTYPE html>`.
  [Example](../reference/languages/html.md#html-struct-005)
- **HTML-STRUCT-006** (should): Set the `lang` attribute on the `<html>` element, as in `<html lang="en">`.
- **HTML-STRUCT-007** (should): Declare `<meta charset="UTF-8">` in the `<head>`.
- **HTML-STRUCT-008** (should): Declare `<meta name="viewport" content="width=device-width, initial-scale=1.0">` in the `<head>`.
- **HTML-STRUCT-009** (should): Give every page a descriptive `<title>`.
- **HTML-STRUCT-010** (must): Give every image an `alt` attribute: descriptive text, or an empty string for decorative images.
  [Example](../reference/languages/html.md#html-struct-010)
- **HTML-STRUCT-011** (must): Give every form input a `<label>`, or an `aria-label` when the label is hidden.
- **HTML-STRUCT-012** (should): Use `<button>` for actions and `<a>` for navigation, not `<div onclick>`.
  [Example](../reference/languages/html.md#html-struct-012)
- **HTML-STRUCT-013** (should): Make every interactive element keyboard accessible.
- **HTML-STRUCT-014** (should): Use ARIA attributes such as `aria-label`, `aria-describedby` and `aria-required` only when semantic HTML is insufficient.
- **HTML-STRUCT-015** (should): Use semantic input types such as `email`, `tel`, `url`, `number` and `date` instead of a generic `text`.
  [Example](../reference/languages/html.md#html-struct-015)
- **HTML-STRUCT-016** (should): Group related inputs with `<fieldset>` and `<legend>`.
- **HTML-STRUCT-017** (should): Add validation attributes to inputs: `required`, `pattern`, `min`, `max`, `minlength`, `maxlength`.
- **HTML-STRUCT-018** (should): Add `autocomplete` attributes to form inputs.
- **HTML-STRUCT-019** (should): Write descriptive link text instead of "click here" or "read more".
- **HTML-STRUCT-020** (should): Open external links with `target="_blank"`.
- **HTML-STRUCT-021** (should): Attach event handlers with JavaScript event listeners instead of inline attributes such as `onclick`.
- **HTML-STRUCT-022** (should): Give every page a meta description of 150-160 characters.
  [Example](../reference/languages/html.md#html-struct-022)
- **HTML-STRUCT-023** (should): Make the meta description unique per page.
- **HTML-STRUCT-024** (should): Declare a canonical URL with `<link rel="canonical">`.
- **HTML-STRUCT-025** (should): Add the Open Graph tags `og:title`, `og:description`, `og:image`, `og:url` and `og:type`.
- **HTML-STRUCT-026** (should): Add structured data as JSON-LD for rich snippets, such as Article or Product.

## Testing

- **HTML-TEST-001** (should): Check accessibility with axe DevTools.
- **HTML-TEST-002** (should): Check performance and accessibility with Lighthouse.
- **HTML-TEST-003** (should): Test with screen readers (NVDA, JAWS or VoiceOver) for assistive technology support.

## Security

- **HTML-SEC-001** (should): Load all resources over HTTPS.
- **HTML-SEC-002** (should): Set a Content Security Policy with `<meta http-equiv="Content-Security-Policy" content="...">`.
  [Example](../reference/languages/html.md#html-sec-002)
- **HTML-SEC-003** (should): Add `rel="noopener noreferrer"` to external links.

## Performance

- **HTML-PERF-001** (should): Load CSS in the `<head>` with `<link>`.
  [Example](../reference/languages/html.md#html-perf-001)
- **HTML-PERF-002** (should): Load JavaScript at the end of `<body>` or with the `defer` attribute.
- **HTML-PERF-003** (should): Lazy-load images below the fold with `loading="lazy"`.
- **HTML-PERF-004** (should): Use the WebP or AVIF image formats.
- **HTML-PERF-005** (should): Use external stylesheets only, without inline styles.
