# Incident: orders with a negative quantity

What happened: an order for -3 items was saved with a total of -750, then failed at payments.
Cause: orders did not check that the quantity is positive.
How we found it: reproduced with curl; wrote a failing test.
Fix: quantity must be greater than 0 (Field(gt=0)); a test keeps it that way.
