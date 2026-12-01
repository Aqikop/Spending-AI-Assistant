# MoMo Auto Spending Categorization

Assigns a spending category to each MoMo payment so users can track budgets without tagging by hand. This file is the project glossary. All data in the demo is simulated.

## Language

**Category**:
A spending bucket a transaction is counted under, such as Food & Drink or Personal transfer.
_Avoid_: tag, type

**Label**:
A category assigned to a receiver or a transaction by a sender, the user or the system. A transaction is "labeled" once it has a category.
_Avoid_: tag, tap result

**Distinct sender**:
A unique account that has transferred money to a given receiver. A receiver paid by many distinct senders behaves like a business, even if it has no business account.
_Avoid_: payer, customer

**Crowd data**:
Anonymous, aggregated facts about the distinct senders of one receiver over the last 30 days: how many there are, when and how much they pay, and what categories they assigned. It never contains another user's raw message. It is used only for receivers that have no merchant ID or MCC, to judge whether the receiver is personal or a business and which category fits. It is re-read for every transaction, and no verdict about a receiver is stored.
_Avoid_: crowd evidence, crowd labels

**Peak hour**:
One of the (at most three) hours of the day when a receiver is paid most often in the last 30 days. A payment is "at a peak hour" when its hour is the same as, or one hour either side of, a peak hour, counting 23:00 and 00:00 as neighbors. A match supports the idea that the receiver is a business.
_Avoid_: busy hour, rush hour

**Unclassified**:
A transaction with no category yet, waiting for the user to choose one. After a set number of days it becomes an auto-labeled suggestion under Other (`AUTO_LABELED`, `is_suggested`) and leaves the pending list. The user can still change it with a tap.
_Avoid_: uncategorized

**User memory**:
The categories one user has chosen for specific receivers. When that user pays the same receiver again, the saved category is used straight away, without crowd data or AI. It is private to the user.
_Avoid_: user history

**Promotion**:
A user's label entering the crowd data. It happens only when the receiver's crowd data would still look healthy with that label included, so one wrong label cannot spread to other users.
_Avoid_: sharing, upload

**Conflict**:
A receiver's crowd data is in conflict when its two most common categories are less than 0.15 apart, as shares of all distinct senders. A conflict caps the result at Low, whatever the AI proposes, so a contested category never spreads.
_Avoid_: disagreement, split

**Thin crowd data**:
A receiver with fewer than 10 distinct senders in the last 30 days. Too few to judge, so the result is always Low, whatever the AI proposes.
_Avoid_: weak data, small sample
