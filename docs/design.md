# Design and accessibility

## Colors

The tokens live in `frontend/src/style.css` as a Tailwind v4 theme (`bg-cta`, `text-text-secondary`, `border-border-strong`, …). The yardstick is WCAG 2.2 AA: 4.5:1 for text, 3:1 for large text and controls.

The original palette fell below that for some pairs. As a result:

- The brand color `#EF5B35` stays for the logo, surfaces and large icons (3.4:1 on white, enough for graphics).
- Buttons with white text and text links use `cta` `#C23A16` (5.4:1), `#A8300F` on hover.
- Secondary text, warning, success, error and info colors are slightly darker than in the original design.
- Inputs, switches and dropdowns have the stronger border `border-strong` `#8A7D76` (3.8:1). The subtle card separation stays.

`frontend/src/styles/contrast.spec.ts` reads the tokens from the CSS file and fails as soon as a pair drops below the minimum.

## Typography

Inter is loaded locally (`@fontsource-variable/inter`). Body text is 16 px, secondary text 15 px, the smallest size 13 px. There are no thin weights; headings are at most `bold`.

## Never color alone

- Messages (`AlertMessage`) and order status (`StatusBadge`) have an icon.
- The availability switch shows "Available" or "Sold out".
- Required fields are marked with `*`; errors appear as text with an icon next to the field.
- The opening status is text with an icon.

## Interaction

- Skip link "Skip to content", visible focus ring, focus moves into the content after every page change, and the page title follows the heading.
- Touch targets in navigation and buttons are at least 44 px high.
- Dialogs trap focus and return it when closed. The custom confirmation dialog (`useConfirm`) replaces `window.confirm`; for destructive actions, focus starts on "Cancel".
- Search follows the combobox pattern with arrow keys, Enter and Escape.
- Loading states are placeholders instead of text, and `prefers-reduced-motion` is respected.

## Not verified

Operation has been tested with a keyboard and in the browser, but not with a screen reader. The end-to-end tests check headings, roles and the mobile layout, but they do not replace an automated accessibility test (for example axe) or a check with assistive technology.
