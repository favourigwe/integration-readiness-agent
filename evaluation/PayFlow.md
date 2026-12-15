# PayFlow · Live case study

One fictional partner, three observed reviews. The same goal and source were used across versions. This is a development case, so report it separately from unseen scenarios.

| Review | Confirmed | Partial | Unknown | Assessment | Labels matching the final rubric |
|---|---:|---:|---:|---|---:|
| V2 | 4 | 2 | 1 | Technical planning | 6/7 |
| V3 | 0 | 0 | 7 | Discovery | 1/7 |
| V3.1 | 3 | 3 | 1 | Technical planning | 7/7 |

The table uses the displayed results from the three local runs. V3.1 expectations were specified before its rerun. The V2 and V3 counts are retrospective comparisons. No raw API responses were available to isolate the cause of the V3 failure.

## Evidence review for V3.1

| Area | Label | Supporting text by passage number | Interpretation |
|---|---|---|---|
| API | Confirmed | 1, 2, 3 | Both GET endpoints are listed. |
| Authentication | Confirmed | 4 | OAuth client credentials are specified. |
| Permissions | Unknown | None | The notes omit required scopes. |
| Testing | Confirmed | 5 | A sandbox includes simulated payments. |
| Delivery | Partial | 6 | Events are described without identifiers. |
| Data | Partial | 2, 3 | The refund fields and linkage are incomplete. |
| Limits | Partial | 7 | The threshold and retry policy are missing. |

The passage numbers were mapped manually from the displayed quotes to case 01. They were not extracted from an API log. V3.1 uses passage references and retrieves source text locally. This avoids losing exact quotes when the model changes formatting. A real passage can still be irrelevant. The new scorer checks the chosen passages against a reference set.

## Interview summary

I tested the same payment integration across three app versions. One review treated all seven requirements as unknown even though the notes named the endpoints and authentication flow. We changed the app to retrieve evidence using numbered passages, then repeated the test. All seven labels matched the rubric in that run. I would use additional independent cases to estimate how well the change generalizes.

## Later benchmark replay

The separate 24-case live benchmark returned Partial for Testing while citing the same sandbox passage. That gave case 01 six matching labels out of seven. Both observations are retained to show the difference between a successful manual example and a repeated evaluation.
