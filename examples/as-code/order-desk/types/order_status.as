// Shared helpers for order statuses, saved in the script library as OrderStatus.
const ORDER_STATUSES = ["open", "shipped", "delivered"];

function isFinalStatus(status) {
  return status === "delivered";
}
