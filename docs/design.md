# Design and accessibility

## Colors

The tokens live in `frontend/src/style.css` as a Tailwind v4 theme (`bg-cta`, `text-text-secondary`, `border-border-strong`, …). The yardstick is WCAG 2.2 AA: 4.5:1 for text, 3:1 for large text and controls.

The palette is called "Tomato": warm white surfaces, tomato red for the brand and actions. Some pairs of the original design fell below the targets, so the values are chosen as follows:

- The brand color `#E53935` is used for the logo, surfaces and large icons (4.1:1 on the page background, 4.2:1 with white icons on it).
- Buttons with white text and text links use `cta` `#B3261E` (6.5:1), `#8F1D17` on hover (8.9:1).
- Body text is `#2B1B19` (15.9:1), secondary text `#6E5D5A` (6.0:1), muted text `#74635F` (5.5:1). All stay above 4.5:1 on every surface, including the tinted ones.
- Errors and destructive actions use raspberry (`#9B1C4B`, 7.9:1 with white) instead of red, so they stay distinguishable from the tomato action color. They always come with an icon and text as well.
- Inputs, switches and dropdowns have the stronger border `border-strong` `#8A7774` (4.1:1 on the page background, 3.7:1 on tinted surfaces). The subtle card separation stays.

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
- Dish actions carry text ("Lock", "Swap"); rare ones sit in an overflow menu (`OverflowMenu`) that opens with Enter, closes with Escape and focuses its first entry.
- Allergens appear as icon plus name on every dish card; incomplete information shows "Allergens unchecked" instead of nothing.
- Messages such as "added to the cart" are merged into one ("3 items added") with an Undo action and sit above the mobile cart bar so they never cover content.
- The cart shows how much is missing for the minimum order value as text and as a progress bar (`role="progressbar"`), and the checkout button says so.
- Order tracking shows the remaining time and a horizontal stepper with the time of each step (`aria-current="step"`); the restaurant dashboard lists open orders oldest first, shows the waiting time and offers an optional sound for new orders.
- Search follows the combobox pattern with arrow keys, Enter and Escape.
- Loading states are placeholders instead of text, and `prefers-reduced-motion` is respected.

## Not verified

Operation has been tested with a keyboard and in the browser, but not with a screen reader. The end-to-end tests check headings, roles and the mobile layout, but they do not replace an automated accessibility test (for example axe) or a check with assistive technology.
