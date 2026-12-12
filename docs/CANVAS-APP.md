# Case Triage: a canvas app for support agents

Case Triage is a Power Apps canvas app on the same Dataverse tables as the report and the
portal. Agents see open cases in SLA order and can assign, respond to, resolve, and create
cases on a tablet or phone.

![The queue on a tablet](screenshots/case-triage-queue.jpg)

![The queue and a case on a phone](screenshots/case-triage-phone.jpg)

## Screens

| Screen | What it does |
|---|---|
| `scrQueue` | Open cases, soonest deadline first, with a color and text SLA badge. Filter by agent, priority, and queue; search by title |
| `scrCase` | Case details, Assign, Log first response, and Resolve (with a confirmation) |
| `scrNew` | Creates a case. The priority sets both SLA deadlines |

The source is in [`canvas-app/`](../canvas-app) as Power Apps YAML, downloaded from the
published app. It is there to read and review. The binary app file isn't included, because it
can hold connection details; the full app is a component of the Case SLA Insights solution.

## How it's built

- **Filtering runs in Dataverse.** The gallery is one `Sort(Filter(...))` with no delegation
  warnings, so it isn't limited to the first 500 rows as the case table grows.
- **Named formulas** hold the colors, the phone breakpoint, and the SLA hours by priority.
- **User-defined functions** `SlaText` and `SlaColor` work out the SLA badge, so the queue and
  the case screen can't disagree. A component would have been the other choice, but canvas
  components can't go inside a gallery.
- **A header component** (`cmpHeader`) with an `OnBack` event is shared by all three screens.
- **Layout formulas** switch at 640 px, so it's one app for tablet and phone.
- **Saves check for conflicts.** Each save reloads the case and compares Modified On. If
  someone else changed it, the app doesn't save; it says so and shows the latest version.
- **Accessibility:** inputs have labels, each case is a real button that can be reached by
  keyboard, and SLA status is text as well as color.

## Tests

Run in Dev, in the Studio preview and the published app, with saved results checked in
Dataverse. Test cases were new records labeled TEST.

| Test | Result |
|---|---|
| App checker: formulas, runtime, accessibility, performance, data source | No findings |
| Queue counts, title search, and agent, priority, and queue filters | Match Dataverse |
| Create a High, Normal, and Low case | Deadlines of 1h/24h, 4h/72h, and 8h/120h |
| Create with a required field empty | Create stays disabled |
| Assign, log first response, resolve | Saved, with correct times |
| Cancel the Resolve confirmation | Case unchanged |
| Resolve before a first response is logged | Resolve stays disabled |
| Two windows change the same case | The stale one doesn't save, and shows the latest version |

The conflict check exists because the first version failed that last test: a stale window
replaced an earlier first-response time, which would have skewed the SLA report.

## Limits

- Agents aren't linked to user accounts, so an agent is picked from a list and there is no
  "my cases" view.
- The conflict check and the save are two steps, so two saves in the same instant could still
  collide. A server-side rule would close that gap.
- Offline use isn't set up.
- Dates are stored as entered (time zone independent), which matches the sample data. A team
  across time zones would need user-local dates.
- The app has been run in Dev only. It isn't in `solution/src` yet; the next **Export from Dev**
  run adds it (see [ALM.md](ALM.md)).
