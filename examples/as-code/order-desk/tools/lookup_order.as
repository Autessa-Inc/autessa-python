// Look up one order by id.
function main(input) {
  const rows = autessadb.query("Orders", { orderId: input.orderId });
  return rows.length ? rows[0] : { error: "No order with that id." };
}
