# Power Pages: customer case portal

A Power Pages site where a customer contact signs in and sees **only their company's cases**,
with SLA targets and a count of open and overdue cases. It uses the same `ep_case` table as the
Power BI report and the model-driven app.

This first slice is about security: web roles, table permissions, and page permissions. Case
submission, case detail pages, and the Web API come later.

## How the security works

```
 Contact (signed in)                     Web role                 Table permissions
 parentcustomerid = Account A  ---->  "Customer Users"  ---->  Case (Account scope, Read,
                                                                     via ep_case_account_account)
 Result: lists, forms and Liquid fetchxml return only cases where ep_account = Account A.
```

| Piece | Setting | Why |
|---|---|---|
| Web role | **Customer Users** (not the built-in Authenticated Users) | Signing in alone grants nothing. Someone has to assign the role, which is how a real agency or company controls access. |
| Table permission: Account | Not created in the first slice | The studio's Account access on the Account table only offers account-to-account relationships, and the My Cases list shows no Account column, so it isn't needed yet. Revisit when a page shows the company record. |
| Table permission: Case | Scope **Account**, relationship `ep_case_account_account`, Read | Cases are filtered to the contact's parent account (Company Name). |
| Page permission | **My Cases** restricted to Customer Users | Anonymous users and users without the role can't open the page at all. |
| Agent table | No permission | Agents are internal, so the portal never shows agent names. |

Account scope was chosen over Contact scope because `ep_case` has an Account lookup and no
Contact lookup, and because in B2B support anyone at the customer company should see the
company's cases. Contact scope would need a new `ep_contact` lookup column.

## Build steps (Dev environment)

Use your developer tenant, never a client one.

### 1. Create the site
1. Go to make.powerpages.microsoft.com and pick the **Dev** environment.
2. **Create a site** > **Start from blank** (or a starter template). Name it
   **Case SLA Customer Portal**. New sites use the **enhanced data model**, which is what lets the
   site go into a solution in step 7.
3. Wait for provisioning to finish (a few minutes).

### 2. Create a portal view of cases
In make.powerapps.com > Solutions > **Case SLA Insights** > Case table > Views > **New view**:
- Name: **Portal - My Cases**
- Columns: Case Number, Title, Category, Priority, Case Status, Opened On, Resolve By,
  Resolved On (leave Agent out)
- Filter: none (the table permission filters the rows). Sort by Opened On, newest first.
- Save and publish.

### 3. Create the web role
Design studio > **Security** > **Web roles** > **New role**: **Customer Users**. Leave
*Authenticated Users role* and *Anonymous Users role* both off.

### 4. Create the table permissions
Design studio > **Security** > **Table permissions** > **New permission**:

| Name | Table | Access type | Relationship | Privileges | Roles |
|---|---|---|---|---|---|
| Cases - own company | Case (`ep_case`) | Account | `ep_case_account_account` | Read | Customer Users |

### 5. Build the My Cases page
1. Create two web templates (**Portal Management** app > **Web Templates** > New, website =
   this site):
   - **My Cases Summary**: [`site/web-templates/my-cases-summary.liquid`](../site/web-templates/my-cases-summary.liquid)
     (open and overdue counts).
   - **My Cases List**: [`site/web-templates/my-cases-list.liquid`](../site/web-templates/my-cases-list.liquid)
     (the 50 most recent cases; `?id=<case guid>` shows a single case).
   Both use the Liquid `fetchxml` tag, which applies table permissions, so neither has an
   account filter.
2. **Pages** > **+ Page**: **My Cases**, blank layout. Page content:
   `{% include 'My Cases Summary' %}` followed by `{% include 'My Cases List' %}`.
3. Page permission on My Cases: **Restrict read**, web role **Customer Users**.
4. **Sync** the site, or clear the cache at `/_services/about`.

Why a Liquid list instead of the studio's List component: the List kept failing with
"Sequence contains no matching element" on the Portal - My Cases view, and the Liquid version
makes the "change the ID in the URL" test possible.

**Check that each piece reached Dataverse.** In this build the design studio showed "Saved"
for a page that was gone after a reload. Query the `mspp_webpages`, `mspp_entitypermissions`
and `mspp_webpageaccesscontrolrules` tables (or open them in the Portal Management app) after
each step. Components created through the Web API instead of the studio also need the role
in their `powerpagecomponent.content` JSON (`adx_entitypermission_webrole` or
`adx_webpageaccesscontrolrule_webrole`); a relationship link alone isn't applied at runtime.

### 6. Create test users and test the security
Sign-in uses the site's default **Microsoft Entra ID** provider, so test users are users in
your developer tenant.

1. Create two test users in Entra ID (portal.azure.com > Users > New user), for example
   `portal.alpha` and `portal.beta`.
2. Sign in to the site once as each one. Power Pages creates a **Contact** for each user.
3. In the Portal Management app (or the Contact form), set each contact's **Company Name**
   (`parentcustomerid`) to a **different** account from the generated data.
4. Give `portal.alpha` the **Customer Users** web role. Leave `portal.beta` with no role for
   now.

A single test contact also works: switch its Company Name and web role between runs and clear
the cache each time. If that contact is a site **Administrator** (the site creator is), it can
open every page through the Administrators role's Grant Change on Home, so the "no role" test
only checks the data, not the page permission.

Results from the 2026-12-11 run (company A: 70 cases, 1 open; company B: 61 cases, 2 open):

| Test | Expected | Result |
|---|---|---|
| Anonymous visitor opens /my-cases | Sign-in prompt, no data | Pass |
| Signed in, no Customer Users role | No case data | Pass: 0 rows, 0 counts (page shell loaded because the contact was an Administrator) |
| Company A | Only company A's cases | Pass: 50 of 50 rows company A; counts 1 and 1 match Dataverse |
| Company B | Only company B's cases | Pass: 50 of 50 rows company B; counts 2 and 2 |
| A company B case ID in `?id=` while signed in as A, and the reverse | No data | Pass: "Case not found"; the user's own case by ID opens |

If the list is empty for alpha, check these in order: the contact's Company Name is set, the
web role is assigned, the case permission's relationship is `ep_case_account_account`, and you
ran **Sync** or cleared the cache (`/_services/about` > Clear cache).

### 7. Put the site under source control
1. In the **Case SLA Insights** solution: **Add existing** > **Site** > Case SLA Customer
   Portal, with **Include all objects**. That adds the site and its components (pages, web
   roles, table permissions, templates) to the solution. Components created later are not
   added automatically: add them as **Site Component** (or with `AddSolutionComponent`) before
   exporting.
2. Run **Export from Dev** in GitHub Actions, as usual (see [ALM.md](ALM.md)). The PR shows the
   site components as XML.
3. Optional readable copy: run `pac pages download --path site/download --webSiteId <id>
   --modelVersion 2` (get the id from `pac pages list`) and commit it. This lets you review
   page code and Liquid as plain files.

After the managed solution is deployed to **Test**, the site record is there but isn't running
yet. Go to make.powerpages.microsoft.com > Test environment > **Inactive sites** > **Reactivate**.
Web role assignments are contact data, not solution data, so assign the role to the Test contacts
again.

### 8. My Documents: contact-scoped file upload
Each signed-in contact can upload files that only they can see, including other contacts at the
same company. Files are stored in a Dataverse **File** column (SharePoint integration needs a
tenant admin, so it was out of scope).

**Table:** Portal Upload (`ep_portalupload`) in the Case SLA Insights solution, with a Contact
lookup `ep_contact` (relationship `ep_portalupload_Contact_contact`) and a File column `ep_file`
(10 MB max). The main form shows Name and File, with Owner hidden.

**Permissions** (both linked to Customer Users, with the role id in the component content JSON):

| Permission | Table | Scope | Privileges |
|---|---|---|---|
| Portal Uploads - own | ep_portalupload | Contact, via `ep_portalupload_Contact_contact` | Read, Create, Write, Append |
| Contact - self | contact | Self | Read, Append To |

Contact - self with Append To is what lets the form link the new row to the signed-in contact.

**Forms and page:**
- **Upload a Document**: a basic form (Insert) with **Associate current portal user** on
  `ep_contact`. A File column can't take a file until the row exists, so this step only saves
  the name, then redirects to the My Documents page with `?id=<new row>`.
- **Attach a File**: a basic form (Edit, record from query string `id`) where the file is
  uploaded. The page shows one form or the other depending on whether `id` is present.
- **My Documents List** web template (`site/web-templates/my-documents-list.liquid`): Liquid
  fetchxml list with download links to `/_api/ep_portaluploads(<id>)/ep_file/$value`.
- Site settings `Webapi/ep_portalupload/enabled` = true and `Webapi/ep_portalupload/fields` =
  `ep_name,ep_file,ep_contact`, so downloads work through the portal Web API.
- Page permission: My Documents - Customer Users only (Restrict Read).

Set the form's on-success redirect with **Redirect to web page** (the lookup), not a relative
URL. With `/my-documents/` in Redirect URL, the save worked but the portal returned a 500.

Results from the 2026-12-11 run (contacts A and B both at company A, both Customer Users):

| Test | Expected | Result |
|---|---|---|
| A uploads two files | Files saved on A's rows, listed, downloadable | Pass |
| A opens the list | Only A's documents | Pass: B's document not shown |
| A requests B's file, row and update through `/_api` | Denied | Pass: 403 on download, read and update |
| A opens B's row in the edit form (`?id=`) | Denied | Pass: "You don't have the appropriate permissions." |
| A row moved from A to B in Dataverse | A loses access | Pass after cache clear: hidden from list, download 403 |
| Anonymous page, API and file requests | Sign-in | Pass: 302 to sign-in |

## Next slices
- **Submit a case:** a Basic form (Insert) on Case, with Create and Append To privileges, and
  `ep_account` set from the user's company in a Liquid or form metadata default.
- **Case detail page:** an Edit/Read-only form linked from the list.
- **Web API for cases:** the same site settings pattern as My Documents (`Webapi/ep_case/...`),
  plus a small JavaScript widget that respects the case table permission.
- **Delete own documents:** add Delete to Portal Uploads - own and a delete button.
- **Deployment settings:** add `deploymentSettings.test.json` when the site needs
  environment-specific values.
