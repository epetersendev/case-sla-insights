# Power Pages: customer case portal

A Power Pages site where a customer contact signs in and sees **only their company's cases**,
with SLA targets and a count of open and overdue cases. It uses the same `ep_case` table as the
Power BI report and the model-driven app.

This first slice is about security: web roles, table permissions, and page permissions. Case
submission, case detail pages, and the Web API come later.

## How the security works

```
 Contact (signed in)                     Web role                 Table permissions
 parentcustomerid = Account A  ---->  "Customer Users"  ---->  Account (Account scope, Read)
                                                               Case    (Account scope, Read,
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
1. **Pages** > **+ Page**: **My Cases**, blank layout.
2. Add a **List** component: table **Case**, view **Portal - My Cases**. Leave *table
   permissions* on (the default). If the studio offers to create permissions, say no, because
   step 4 already created them.
3. Above the list, add the open/overdue summary:
   - Open the **Portal Management** app > **Web Templates** > New: name **My Cases Summary**, website =
     this site, source = the contents of
     [`site/web-templates/my-cases-summary.liquid`](../site/web-templates/my-cases-summary.liquid).
   - Back in design studio, edit the page code (**Edit code** opens VS Code for the Web) and add
     `{% include 'My Cases Summary' %}` above the list.
4. **Set up** > page permissions for My Cases: **Restrict read** to **Customer Users**.
5. **Sync** the site.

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

Check each of these and take screenshots for the README:

| Test | Expected |
|---|---|
| Anonymous visitor opens /my-cases | Sign-in prompt or access denied, no data |
| `portal.beta` (signed in, no role) opens /my-cases | Access denied (page permission) |
| `portal.alpha` opens /my-cases | Only cases whose Account is alpha's company. The count matches a filtered view in the model-driven app. |
| Give beta the role, then compare | Beta sees a different set of cases, none of alpha's |
| Summary tiles | Open and overdue counts cover only the user's company |

If the list is empty for alpha, check these in order: the contact's Company Name is set, the
web role is assigned, the case permission's relationship is `ep_case_account_account`, and you
ran **Sync** or cleared the cache (`/_services/about` > Clear cache).

### 7. Put the site under source control
1. In the **Case SLA Insights** solution: **Add existing** > **Site** > Case SLA Customer
   Portal. That adds the site and its components (pages, web roles, table permissions,
   templates) to the solution.
2. Run **Export from Dev** in GitHub Actions, as usual (see [ALM.md](ALM.md)). The PR shows the
   site components as XML.
3. Optional readable copy: run `pac pages download --path site/download --webSiteId <id>
   --modelVersion 2` (get the id from `pac pages list`) and commit it. This lets you review
   page code and Liquid as plain files.

After the managed solution is deployed to **Test**, the site record is there but isn't running
yet. Go to make.powerpages.microsoft.com > Test environment > **Inactive sites** > **Reactivate**.
Web role assignments are contact data, not solution data, so assign the role to the Test contacts
again.

## Next slices
- **Submit a case:** a Basic form (Insert) on Case, with Create and Append To privileges, and
  `ep_account` set from the user's company in a Liquid or form metadata default.
- **Case detail page:** an Edit/Read-only form linked from the list.
- **Web API:** site settings `Webapi/ep_case/enabled` = true and `Webapi/ep_case/fields`, plus a
  small JavaScript widget that respects the same table permissions.
- **Deployment settings:** add `deploymentSettings.test.json` when the site needs
  environment-specific values.
