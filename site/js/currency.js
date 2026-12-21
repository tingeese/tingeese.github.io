// Prices are written in US dollars. A visitor whose time zone is in a country that uses the euro
// sees the same numbers in euros (Robert, 2026-12-21): the page's prices are a guide, not terms,
// so they are shown 1:1 and not converted. Without script the dollars stay.

const EURO_ZONES = new Set([
  'Europe/Amsterdam', 'Europe/Andorra', 'Europe/Athens', 'Europe/Berlin', 'Europe/Bratislava',
  'Europe/Brussels', 'Europe/Busingen', 'Europe/Dublin', 'Europe/Helsinki', 'Europe/Lisbon',
  'Europe/Ljubljana', 'Europe/Luxembourg', 'Europe/Madrid', 'Europe/Malta', 'Europe/Mariehamn',
  'Europe/Monaco', 'Europe/Nicosia', 'Europe/Paris', 'Europe/Podgorica', 'Europe/Riga',
  'Europe/Rome', 'Europe/San_Marino', 'Europe/Sofia', 'Europe/Tallinn', 'Europe/Vatican',
  'Europe/Vienna', 'Europe/Vilnius', 'Europe/Zagreb', 'Asia/Nicosia', 'Asia/Famagusta',
  'Atlantic/Azores', 'Atlantic/Canary', 'Atlantic/Madeira', 'Africa/Ceuta',
]);

export function currencyFor(timeZone) {
  return EURO_ZONES.has(timeZone) ? 'EUR' : 'USD';
}

const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
const currency = currencyFor(zone);

if (currency !== 'USD') {
  const format = new Intl.NumberFormat(document.documentElement.lang || 'en', {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  });
  for (const el of document.querySelectorAll('[data-price]')) {
    el.textContent = format.format(Number(el.dataset.price));
  }
}
