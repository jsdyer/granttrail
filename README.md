# Grant Trail

[Search federal disclosures on CoolCode.ca](https://coolcode.ca/granttrail/) or [browse the collection pages](https://coolcode.ca/granttrail/collections/).

<!-- coolcode:guide -->
Search federal grant and contribution disclosures for a recipient, community, riding or agreement number. Try Judo Canada, then open 1375180. Four original disclosures use that agreement number. Only one reference has a matching amendment in the December 2026 edition. Compare the full values under that reference, or choose Individual rows to inspect the search matches. Each example starts a fresh search. Select a bar to search one collection or its title to browse locations. Press Enter in the search box to jump to matches. Narrow the results by collection or province. The four initial collections cover Canadian Heritage’s Sport Support Program and named streams, Accessibility Standards Canada, CanNor and PacifiCan. Open the federal record to check the reporting department’s wording. Recipient addresses locate the organization and can differ from where its work happens. An amendment gives a revised agreement value in Canadian dollars. Adding it to the original would double count funding.
Choose Sport Support to compare Canadian Heritage’s contract suppliers in Contract Patterns. Try Yell Canada in BC to search Charity Flows by the recipient’s name and province. Confirm the organization independently before using charity figures.
<!-- /coolcode:guide -->

For business owners looking for support, [Program Shelf](https://coolcode.ca/programshelf/) lists programs and services recorded by ISED and directs visitors to the provider for current intake.

## Coverage and source

Uses the [Government of Canada grants and contributions dataset](https://open.canada.ca/data/en/dataset/432527ab-7aac-45b5-81d6-7597107a7013), under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). The DataStore provides the records from resource 1d15a62f-5656-49ad-8c88-f40ce689d831. Three departmental collections include all returned records for that reporting agency. When the DataStore returns zero rows, the collector verifies the complete federal CSV from that same resource and rebuilds every collection from it. The published manifest and collection pages identify which source was used. For Canadian Heritage the collector searches the English program field for “Sport Support Program”. Agreement titles use French when the English title is absent. Search also includes operating names when available.

Counts refer to disclosed rows, including amendments. The departments identify original records with amendment number 0. Reported values are full agreement amounts, so the site gives no spending totals. Official links open the federal register’s current view for that reference. Earlier agreement values can be checked against the bulk dataset. Some records lack a riding, city or a descriptive title. Different government funding programs may share recipients. Other departments remain searchable in the [full federal register](https://search.open.canada.ca/grants/).

## Reading a reference history

[Search Judo Canada](https://coolcode.ca/granttrail/#q=Judo+Canada) or [inspect 1375180](https://coolcode.ca/granttrail/#q=1375180). In the edition checked on 2026-12-12, the recipient search finds 30 rows, 29 originals, one amendment and 16 distinct department and agreement-number combinations. Under Canadian Heritage reference 016-2024-2025-Q4-1375180, amendment 3 reports $4,603,000 CAD against $401,500 originally, a difference of $4,201,500. Versions 1 and 2 are absent from that reference. The other three originals stay separate. None of these figures measures cash paid.

Counts use the matching rows before pagination. Each history uses the exact department and disclosure reference. Versions outside the search are marked as context. We order versions numerically and calculate the change in cents from a single original to the highest published version, leaving it blank when amounts or version order are ambiguous. Reuse warnings count original disclosures across the entire saved edition for that department and nonblank number. Missing numbers never group together. Separate references, agreement numbers and recipient names cannot establish distinct funding, so recipient totals are withheld. To look up an earlier value, use the federal data link under the grouping explanation and match owner_org, ref_number and amendment_number. Choose Individual rows to review only the matching disclosures. The link fragment retains this view.

The manifest distinguishes the federal resource’s last modification date from the time CoolCode finished checking it. Search ordering uses the reported amendment date, or the start date when the former is missing. A location page is published for a recognized Canadian province or territory when that collection has five or more records with a recipient address there. All records remain searchable, including records with incomplete geography.

## Comparing other public records

[Search Yell Canada](https://coolcode.ca/granttrail/#q=Yell+Canada). The Charity Flows link passes the public recipient name and Canadian province in a URL fragment. It opens a search, leaving you to check the account. An organization can have a different registered name, operate in several provinces or be absent from the charity register. The disclosure file shown here has no CRA charity account identifier. For a search covering one reporting organization, the supplier link passes its exact federal department identifier to Contract Patterns. Neither link shares the visitor’s own search terms.

## Expand or customize

Edit `config/collections.json` to add a unique ID, title, scope explanation and DataStore filters with an `owner_org`. An optional `query` object searches the indicated federal DataStore fields. Choose disjoint collections so a record is included only once. For another reporting department, optionally add its official name to the departments map in web/app.mjs. Unmapped entries display their department code. Then run:

```sh
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
```

Commit the configuration and validated snapshots to publish. Prior successful editions are retained in Git. Weekly checks run Fridays at 15:23 UTC and can also be dispatched manually. Changes to the collector or collection definitions on main trigger a fresh check. A failed or partial refresh does not deploy or commit a changed edition. The collector checks pagination totals, duplicate source IDs, empty collections and source replacement during a fetch. The site builds offline from the last saved edition.

### Recover an empty DataStore

The federal DataStore can temporarily return zero even for an unfiltered request. In that case the collector falls back to the current federal CSV (about 2.5 GB in December 2026). It checks the exact size and publisher MD5 from the resource metadata, required columns, collection coverage and the edition before and after processing. An empty or incomplete replacement is rejected. The file contains fields the site excludes. Keep it outside the repository and remove it after verification.

For an independent check, download the current official `grants.csv` linked from the dataset and run `python3 scripts/refresh.py --bulk-file /path/to/grants.csv`. The same checks apply. Run the tests and build above, review the differences, then commit the validated files under `web/data/`.

CSV recovery compares `owner_org` exactly. For Sport Support it accepts the exact English program name and hyphenated streams starting with that name. This explicit rule can differ from a federal full-text search. A new query or additional filter needs a reviewed CSV rule before fallback can serve it. A changing page total or truncated API page still fails validation.

Search and filtering take place in the browser. Shared search links put selections in their URL fragment. No search history is stored by the tool. The pages link directly to the source and do not require a CoolCode account.
