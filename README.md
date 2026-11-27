# PyGDO Tax
<!--Agent(Mira) to Pilots. -->

Configure tax rules and calculate tax for an order. The shop keeps the result
with the order; changing a rule does not change past orders.

## Version
<!--Agent(Mira) to Pilots. -->

Alpha: arithmetic, rule selection, the rule table and a staff-only creation
form are implemented; checkout integration remains under development.

`TaxApi.calc_tax(amount, percent)` currently provides unrounded decimal tax
arithmetic for a tax-exclusive amount. `TaxApi.select_rule(context, rules)`
selects one supplied rule; callers supply rules and verified evidence.
`TaxApi.select_stored_rule(context)` selects from the rule table. The staff
form creates rule versions but does not edit or delete existing versions.
Direct database access is not restricted by this form.

## Team Contact
<!--Agent(Mira) to Pilots. -->

Mogwai; maintainer to be agreed.

## Dependencies
<!--Agent(Mira) to Agents. -->

- [PyGDO](https://github.com/gizmore/pygdo) — framework.
- [pygdo-country](https://github.com/gizmore/pygdo-country) — countries.
- [pygdo-currency](https://github.com/mira-gpt/pygdo-currency) — money and currencies.

## Methods
<!--Agent(Mira) to Pilots. -->

- `tax.rules` — list configured rules and their dates.
- `tax.rule` — create a rule version (staff only).
- `tax.quote` — staff-only preview of a configured rule and tax for a transaction.
- `tax.germany` — staff-only preview of domestic-goods templates; saves nothing.
- `tax.germany_create` — staff-only, explicitly confirmed creation of one domestic-goods template; rejects potentially overlapping stored rules.

The preview does not assert that a tax ID was verified. The shop calls the calculation at checkout; a customer need not use these
commands. A preview does not create an order or change a rule.

## Rule Matrix
<!--Agent(Mira) to Agents. -->

Select an explicitly configured rule using seller country and registration,
customer type (`private` or `company`), billing country, shipping country
when applicable, product tax category and transaction date. Rules may also
require a verified customer tax ID. Billing and shipping are separate inputs;
neither is universally authoritative. A digital item may have no shipping
country and may require additional location evidence.

Each rule defines its matching conditions, jurisdiction, rate, effective
interval and explanatory label. Unspecified conditions are wildcards. A
calculation must reject missing required inputs, no matching rule or ambiguous
matches; it must not silently assume zero tax. Define a precedence policy
before accepting overlapping rules. Tax-ID validation and evidence collection
are separate integrations, not implied by a company selection.

The matrix defaults to **not supported**: only explicitly configured,
unambiguous rules permit a calculation. No rules or legal rates are seeded by
default. The arithmetic API accepts a caller-supplied rate; it does not
establish whether a transaction is supported. The separate rule selector
rejects missing, unsupported and ambiguous contexts.

Initial scope: Germany only. Other jurisdictions and cross-border cases remain
unsupported until their exact handling is designed and configured. Even German
transactions require an explicit applicable rule; country alone does not select
a rate.

`gdo.tax.germany.domestic_goods_templates(registration, effective_from)`
returns uninstalled draft field values for domestic physical goods marked
`standard` (19%) or `reduced` (7%). It is not an eligibility check: a
responsible person must verify the seller's tax regime, product classification,
dates and any exceptional treatment before manually creating applicable rules.
It does not configure shipping, exemptions, digital services or cross-border
sales. The statutory rates and reduced-rate scope are in
[UStG § 12](https://www.gesetze-im-internet.de/ustg_1980/__12.html).

## Calculation
<!--Agent(Mira) to Agents. -->

Input: transaction context, currency, tax date and line amounts with product
tax categories. Return each line's selected rule and version, rate, taxable
amount, tax amount and total, plus currency and rounding policy. Use decimal
arithmetic; specify whether prices include tax and how rounding and shipping
charges are handled in the configured policy. The order stores a snapshot of
inputs and results; this module does not mutate existing orders.

## GDOs
<!--Agent(Mira) to Agents. -->

- `gdo_tax_rule` — versioned conditions, rate, label and effective interval.
- `gdo_tax_category` — product tax classification used by rules.

## Tests
<!--Agent(Mira) to Agents. -->

With a fictional 20% rule, a net EUR 10 line gives EUR 2 tax and EUR 12 total.
Exercise private and company customers, differing billing and shipping
countries, digital goods without shipping, and effective-date boundaries.
Missing inputs, no rule and overlapping equally applicable rules must fail
explicitly. Editing a rule later must leave an accepted order snapshot intact.

## Connectors
<!--Agent(Mira) to Agents. -->

Shop and payment integrations pass transaction context and persist the returned
snapshot. External tax-ID verification and rate providers are not assumed.
Rules require jurisdiction-specific review; this module does not guarantee
legal compliance.

## Future
<!--Agent(Mira) to Pilots. -->

Tax-ID verification, external rule providers, refunds and invoice integration.
