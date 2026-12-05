---
id: CSS
dimension: language
title: CSS
globs: ["**/*.css", "**/*.scss"]
no-additions: [TYPE, ERR, DEP, DOC, SEC, CONC]
---

# CSS

## Tooling and formatting

- **CSS-TOOL-001** (should): Put one selector per line.
- **CSS-TOOL-002** (should): Alphabetize the properties within a rule block.
  [Example](../reference/languages/css.md#css-tool-002)
- **CSS-TOOL-003** (should): Lint with Stylelint using `stylelint-config-standard`.
  [Example](../reference/languages/css.md#css-tool-003)
- **CSS-TOOL-004** (should): Configure Stylelint with `max-nesting-depth: 3`, `selector-max-id: 0` and `declaration-block-no-duplicate-properties`.

## Naming

- **CSS-NAME-001** (should): Name classes with the BEM methodology: `.block__element--modifier`.
  [Example](../reference/languages/css.md#css-name-001)
- **CSS-NAME-002** (should): Write class names in lowercase with hyphens: `.my-component`, not `.myComponent`.
- **CSS-NAME-003** (should): Give custom properties semantic names such as `--color-primary`, not `--blue`.

## Structure and idioms

- **CSS-STRUCT-001** (should): Organize styles by component, keeping related styles together.
  [Example](../reference/languages/css.md#css-struct-001)
- **CSS-STRUCT-002** (should): Style with classes only, not IDs.
- **CSS-STRUCT-003** (must): Do not over-qualify selectors with an element, such as `div.classname`; use the class alone.
- **CSS-STRUCT-004** (should): Nest selectors at most 3 levels deep.
- **CSS-STRUCT-005** (should): Use attribute selectors such as `input[type="text"]` for form inputs.
  [Example](../reference/languages/css.md#css-struct-005)
- **CSS-STRUCT-006** (should): Keep specificity low by using single class selectors.
- **CSS-STRUCT-007** (should): Avoid `!important` except in utility classes; fix specificity with class modifiers instead.
- **CSS-STRUCT-008** (should): Lay out with Flexbox or Grid instead of floats.
- **CSS-STRUCT-009** (should): Lay out pages with Grid and components with Flexbox.
- **CSS-STRUCT-010** (should): Write styles mobile-first, with `min-width` media queries.
  [Example](../reference/languages/css.md#css-struct-010)
- **CSS-STRUCT-011** (should): Use the breakpoints 768px, 1024px and 1440px.
- **CSS-STRUCT-012** (should): Size with relative units (`rem`, `em`, `%`, `vw`, `vh`) instead of `px`; use `rem` or `em` for font sizes.
- **CSS-STRUCT-013** (should): Use `clamp()` for fluid typography and spacing.
  [Example](../reference/languages/css.md#css-struct-013)
- **CSS-STRUCT-014** (should): Define colors, spacing, typography and transitions as custom properties in `:root`.
  [Example](../reference/languages/css.md#css-struct-014)
- **CSS-STRUCT-015** (should): Scope component-specific custom properties to the component for overrides.
- **CSS-STRUCT-016** (should): Replace magic numbers with custom properties that have semantic names.
- **CSS-STRUCT-017** (should): Limit font families to 2-3 in total.
- **CSS-STRUCT-018** (should): Set `line-height` as a unitless ratio: 1.6 for body text, 1.2 for headings.
  [Example](../reference/languages/css.md#css-struct-018)
- **CSS-STRUCT-019** (should): Create color variants with `color-mix()` instead of more color variables.
  [Example](../reference/languages/css.md#css-struct-019)
- **CSS-STRUCT-020** (should): Meet WCAG AA contrast: 4.5:1 for text, 3:1 for UI components.
- **CSS-STRUCT-021** (must): Do not rely on color alone to convey information; add icons, patterns or text.
- **CSS-STRUCT-022** (should): Respect motion preferences with a `prefers-reduced-motion: reduce` media query.
  [Example](../reference/languages/css.md#css-struct-022)
- **CSS-STRUCT-023** (should): Make focus visible with a `:focus-visible` outline of 2px solid with an offset, instead of removing the outline.
- **CSS-STRUCT-024** (should): Support high contrast mode with a `prefers-contrast: high` media query.
- **CSS-STRUCT-025** (should): Use container queries (`container-type` and `@container`) for components that adapt to their container.
  [Example](../reference/languages/css.md#css-struct-025)
- **CSS-STRUCT-026** (should): Use native CSS nesting with `&` for a component's child and state selectors.
  [Example](../reference/languages/css.md#css-struct-026)
- **CSS-STRUCT-027** (should): Order styles with cascade layers: `@layer reset, base, components, utilities;`.
  [Example](../reference/languages/css.md#css-struct-027)

## Testing

- **CSS-TEST-001** (should): Test responsive layouts at the breakpoints 320px, 768px, 1024px and 1440px.

## Performance

- **CSS-PERF-001** (should): Avoid the universal selector `*`.
- **CSS-PERF-002** (should): Use shorthand properties, such as `margin: 10px`, instead of separate properties.
  [Example](../reference/languages/css.md#css-perf-002)
- **CSS-PERF-003** (should): Animate only `transform` and `opacity`.
- **CSS-PERF-004** (should): Limit each element to a single `box-shadow`.
- **CSS-PERF-005** (should): Name the properties to animate in `transition` instead of `all`.
- **CSS-PERF-006** (should): Load web fonts with `font-display: swap`.
