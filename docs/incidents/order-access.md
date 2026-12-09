# Incident: one customer could read another customer's order (found before launch)

What happened: by changing the order number in GET /orders/{id}, a signed-in customer could read another customer's order.
Cause: GET /orders/{id} checked that the caller was signed in (authentication), but not that the order was theirs (authorisation).
How we found it: in testing before launch, by changing the order number while signed in as another user; reproduced with two test users' tokens, and a failing test.
Fix: GET /orders/{id} answers 404 unless the order belongs to the caller. A test keeps it that way.
Prevention: every API that returns one record must check who owns it.
