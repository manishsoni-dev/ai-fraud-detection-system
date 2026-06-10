/**
 * Formats a decimal risk rate or ratio into a percentage string.
 * e.g., 0.991479 -> 99.15%
 */
export const formatPercent = (value: number | undefined | null): string => {
  if (value === undefined || value === null) return '0.00%';
  return `${(value * 100).toFixed(2)}%`;
};

/**
 * Formats an integer volume count into a localized comma-separated string.
 * e.g., 51620 -> 51,620
 */
export const formatNumber = (value: number | undefined | null): string => {
  if (value === undefined || value === null) return '0';
  return value.toLocaleString();
};

/**
 * Formats a numeric value into a localized currency string.
 * e.g., 200000 -> $200,000.00
 */
export const formatCurrency = (value: number | undefined | null): string => {
  if (value === undefined || value === null) return '$0.00';
  return value.toLocaleString('en-US', {
    style: 'currency',
    currency: 'USD',
  });
};
