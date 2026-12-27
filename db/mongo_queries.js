// Cases sent to a human, most urgent first (the demo query).
// Run: docker compose exec -T mongo mongosh --quiet repair < db/mongo_queries.js
db.decision_logs.find(
  { sent_to_human: true },
  { _id: 0, visit_id: 1, customer: 1, action: 1, reason: 1, handoffs: 1 }
).sort({ priority: 1, visit_id: 1 })
