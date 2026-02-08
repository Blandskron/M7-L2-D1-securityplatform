curl http://127.0.0.1:8000/api/events/

curl -X POST http://127.0.0.1:8000/api/events/create/ \
-H "Content-Type: application/json" \
-d "{
  \"source\": \"auth-service\",
  \"severity\": \"HIGH\",
  \"message\": \"Multiple failed login attempts\",
  \"event_timestamp\": \"2026-02-08T15:10:00\"
}"

curl http://127.0.0.1:8000/api/events/1/

curl -X PUT http://127.0.0.1:8000/api/events/1/update/ \
-H "Content-Type: application/json" \
-d "{
  \"severity\": \"CRITICAL\",
  \"message\": \"Account temporarily locked\"
}"

curl -X DELETE http://127.0.0.1:8000/api/events/1/delete/

