# ALM: moving the solution from Dev to Test

The Dataverse side of this project (tables, columns, forms, views, and the model-driven app)
lives in the **Case SLA Insights** solution. Source control is the system of record:

```
 Dev environment            GitHub                                   Test environment
 (unmanaged, you build) --> Export from Dev --> PR (XML diff review)
                                                   | merge
                                                   v
                                     Build and deploy: pack managed,
                                     Solution Checker, stamp version
                                                   | approval ("test" environment)
                                                   v
                                     import managed  ---------------->  (managed, read-only)
```

| Piece | Where |
|---|---|
| Unpacked solution source | `solution/src` (one XML file per component) |
| Export from Dev, open a PR | `.github/workflows/export-from-dev.yml` (run by hand) |
| Build, check, deploy to Test | `.github/workflows/build-deploy.yml` (PRs build; merges to `main` deploy) |

**Rules this setup enforces**
- Change things only in Dev. Test only ever gets a **managed** solution, so nobody can edit it
  there and drift away from source control.
- Every change goes through a pull request, so there's a reviewable diff of exactly which
  columns, forms, or views changed.
- The build stamps the version as `1.0.<run number>.0`, so each deployment is an upgrade.
- Deploying to Test waits for approval on the GitHub `test` environment.
- No credentials are in the repo. The pipeline reads them, and the environment URLs it connects
  to, from GitHub secrets and variables.
- The exported source does contain two addresses: the Dev environment URL, inside the packed
  canvas app (`.msapp`), and the portal's web address, in `Assets/powerpagesites.xml`. Neither
  gives access without signing in. Check each export for anything else before merging it.

## One-time setup

Use your own developer tenant, never a client one.

### 1. Create the Test environment
1. Go to make.powerapps.com, open the environment picker, and choose **Try it now / Developer
   environment** (the free Developer Plan allows up to three), or use the Power Platform admin
   center > Environments > **New** with type **Developer**.
2. Name it **Case SLA Test**, with Dataverse turned on.
3. Copy its URL (like `https://orgxxxx.crm.dynamics.com`) for step 4. Do the same for Dev.

### 2. Create the service principal (Entra ID app registration)
1. portal.azure.com > Microsoft Entra ID > App registrations > **New registration**, name
   `github-power-platform`, single tenant, no redirect URI.
2. Certificates & secrets > **New client secret** (choose an expiry you'll remember). Copy the
   value right away; it's shown only once.
3. From the Overview page, copy the **Application (client) ID** and **Directory (tenant) ID**.

No API permissions are needed. Dataverse access comes from the application user in step 3.

### 3. Add the app as an application user in both environments
For **Dev** and **Test**: Power Platform admin center > the environment > Settings > Users +
permissions > **Application users** > New app user > pick `github-power-platform`, choose the
root business unit, and give it the **System Administrator** role.

### 4. Configure GitHub (repo Settings)
- **Secrets and variables > Actions > Secrets:** `PP_APP_ID`, `PP_CLIENT_SECRET`, `PP_TENANT_ID`
- **Secrets and variables > Actions > Variables:** `DEV_ENV_URL`, `TEST_ENV_URL`
- **Environments > New environment** `test` > Required reviewers: yourself
- **Actions > General > Workflow permissions:** turn on *Allow GitHub Actions to create and
  approve pull requests*

### 5. First run
1. Actions > **Export from Dev** > Run workflow (summary: "Initial export"). The first export
   adds the managed metadata that the managed build needs, so run it before any deploy.
2. Review and merge the PR it opens.
3. The merge starts **Build and deploy**. Approve the `test` deployment when it asks.
4. Open Test and check that the Case SLA Insights app and tables are there, as managed.

## The everyday loop

1. Make a change in Dev (add a column, change a form, add a view).
2. Run **Export from Dev** with a one-line summary.
3. Review the XML diff in the PR and merge it.
4. Approve the deployment to Test.

To work locally instead, install the Power Platform CLI
(`dotnet tool install --global Microsoft.PowerApps.CLI.Tool`), then run `pac auth create`,
`pac solution export`, and `pac solution unpack --packagetype Both`.

## Next steps

- **Deployment settings file:** when the solution gains flows, connection references, or
  environment variables (the Power Pages portal and AI Builder steps), add a
  `deploymentSettings.test.json` so Test gets its own values on import.
- **Power Platform pipelines:** set up the built-in, in-product pipelines for the same
  Dev → Test path and compare them with this GitHub approach. They may need Managed
  Environments.
- **Production stage:** add a Prod environment and a second deploy job that follows Test.
