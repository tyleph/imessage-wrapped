import { DurableObject } from "cloudflare:workers";
import { handle, forward } from "./sponsor.mjs";

export class Wallet extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(
      "CREATE TABLE IF NOT EXISTS budget(id INTEGER PRIMARY KEY, spent INTEGER NOT NULL)",
    );
    this.sql.exec("INSERT OR IGNORE INTO budget VALUES(1,0)");
  }
  fetch(request) {
    const sql = this.sql;
    // Each conditional debit is a single committed SQLite statement before network I/O.
    const ledger = {
      spent: () => sql.exec("SELECT spent FROM budget WHERE id=1").one().spent,
      debit: (amount, limit) =>
        sql
          .exec(
            "UPDATE budget SET spent=spent+? WHERE id=1 AND spent+?<=? RETURNING spent",
            amount,
            amount,
            limit,
          )
          .toArray().length === 1,
      refund: (amount) =>
        sql.exec("UPDATE budget SET spent=spent-? WHERE id=1", amount),
    };
    return forward(request, ledger, this.env.FIREWORKS_API_KEY);
  }
}
export default { fetch: handle };
