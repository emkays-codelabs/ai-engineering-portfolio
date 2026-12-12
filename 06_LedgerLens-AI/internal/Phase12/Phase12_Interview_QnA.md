# Phase 12 Interview Q&A: the frontend

**Q1. How do you stop the UI and the API drifting apart?**
A contract test calls every client function and checks the method and path against a snapshot of the API's OpenAPI document; a backend test fails if the snapshot is out of date.

**Q2. Does the UI calculate anything?**
No. Money is a string from the server, formatted for display. A test scans the sources for arithmetic on money.

**Q3. Why no login?**
ADR-10 chose a recorded reviewer name over authentication for this release. The entry screen says so. Roles and two-person approval are future scope.

**Q4. What bug did testing find?**
Typing in the confirmation dialog lost focus after every character, because an effect depended on an inline callback. A test that types a name caught it.

**Q5. What did you give up?**
TypeScript is pinned to 6 because the linter does not support 7 yet. The old simulated progress view and invoice-position tab were removed because the API does not expose that data.

**Q6. How is a decision made safe?**
The API validates it, a blank name is refused, a second decision on a closed finding is refused, and the screens show the server's error text.
