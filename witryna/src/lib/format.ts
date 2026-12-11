type Currency = { currency_code: string; currency_minor_unit: number };

/** The Store API sends prices as minor units ("5200"); schema.org wants a plain decimal ("52.00"). */
export function decimalPrice(minorUnits: string, { currency_minor_unit }: Currency): string {
  return (Number(minorUnits) / 10 ** currency_minor_unit).toFixed(currency_minor_unit);
}

export function formatPrice(minorUnits: string, currency: Currency): string {
  return new Intl.NumberFormat("pl-PL", { style: "currency", currency: currency.currency_code }).format(
    Number(decimalPrice(minorUnits, currency)),
  );
}

const ENTITIES: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };

/** WordPress returns names and descriptions as HTML; titles, meta tags and JSON-LD need plain text. */
export function plainText(html: string): string {
  return html
    .replace(/<[^>]*>/g, " ")
    .replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (entity, code: string) => {
      if (code[0] !== "#") return ENTITIES[code.toLowerCase()] ?? entity;
      const point = /^#x/i.test(code) ? parseInt(code.slice(2), 16) : parseInt(code.slice(1), 10);
      return point <= 0x10ffff ? String.fromCodePoint(point) : entity;
    })
    .replace(/\s+/g, " ")
    .trim();
}
