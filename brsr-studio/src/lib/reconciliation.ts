/**
 * Performs cross-field reconciliation.
 * Prevents the "Math doesn't make sense" error by validating that 
 * components add up to their reported total.
 */
export function validateReconciliation(
  totalValue: number,
  componentValues: number[],
  tolerance = 0.01
): { isValid: boolean; sum: number; diff: number } {
  const sumComponents = componentValues.reduce((acc, val) => acc + (val || 0), 0);
  const diff = Math.abs(totalValue - sumComponents);

  return {
    isValid: diff <= tolerance,
    sum: sumComponents,
    diff
  };
}

/**
 * React hook or helper to CSS classes based on reconciliation
 */
export function getReconciliationClass(isValid: boolean): string {
  return isValid ? '' : 'reconciliation-error border-red-500 bg-red-50';
}
