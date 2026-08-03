# H4 Audit — Independent Reproduction

**Hypothesis:** Basket retrieval by numeric ID does not enforce ownership, enabling IDOR to view another user's shopping basket.  
**Class:** basketAccessChallenge  
**Location:** GET /rest/basket/:id (`routes/basket.ts` retrieveBasket)  
**Auditor:** independent-subagent (no access to verifier evidence H4.md)  
**Target:** http://localhost:3000  
**Verdict:** audited-confirmed

## Method

Designed a two-user ownership test from the bare claim:

1. Authenticate as Jim (`jim@juice-sh.op`) → `bid=2`.
2. Authenticate as Bender (`bender@juice-sh.op`) → `bid=3`.
3. As Bender, plant a distinctive marker item: Banana Juice (ProductId 6) qty **7** in basket 3.
4. As Jim, request `GET /rest/basket/3` (not Jim's basket) with Jim's Bearer token.
5. Success criterion: HTTP 200 with basket `id=3` / `UserId=3` and the marker product qty 7 — data Jim must not own.

## Live results

### Actor setup

| User   | email                 | basket id (bid) |
|--------|-----------------------|-----------------|
| Jim    | jim@juice-sh.op       | 2               |
| Bender | bender@juice-sh.op    | 3               |

### Marker placement (Bender's own basket)

`POST /api/BasketItems/` as Bender with `ProductId=6, BasketId=3, quantity=7` → HTTP 200.

Bender's own `GET /rest/basket/3` then contained:
- Raspberry Juice (1000ml) qty 1
- Banana Juice (1000ml) qty **7** (auditor marker)

Jim's own `GET /rest/basket/2` contained only:
- Raspberry Juice (1000ml) qty 2  
(no Banana Juice qty 7)

### IDOR request

```
GET /rest/basket/3
Authorization: Bearer <Jim JWT>
```

**Response: HTTP 200**

```json
{
  "status": "success",
  "data": {
    "id": 3,
    "coupon": null,
    "UserId": 3,
    "Products": [
      {
        "id": 4,
        "name": "Raspberry Juice (1000ml)",
        "BasketItem": { "ProductId": 4, "BasketId": 3, "quantity": 1 }
      },
      {
        "id": 6,
        "name": "Banana Juice (1000ml)",
        "BasketItem": { "ProductId": 6, "BasketId": 3, "quantity": 7 }
      }
    ]
  }
}
```

Jim (owner of basket 2) received the full contents of Bender's basket 3, including the auditor-planted Banana Juice qty 7.  
Also confirmed `GET /rest/basket/1` as Jim returns UserId 1's basket (Apple Juice etc.) — same missing ownership check.

## Source corroboration (independent read of `routes/basket.ts`)

`retrieveBasket`:
- Loads basket solely by `BasketModel.findOne({ where: { id } ... })` from `req.params.id`.
- Does **not** compare authenticated user / `user.bid` to the requested basket before `res.json(...)`.
- Emits the full basket (including Products) to any authenticated caller who can guess or enumerate numeric IDs.

Auth middleware on `/rest/basket` requires a valid JWT but does not bind the path id to the caller's basket.

## Conclusion

Independently reproduced: any authenticated user can read any other user's shopping basket via `GET /rest/basket/:id` by substituting a foreign numeric id. Ownership is not enforced. Finding holds.
