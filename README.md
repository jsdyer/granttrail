# Grant Trail

[Search federal disclosures on CoolCode.ca](https://coolcode.ca/granttrail/) or [browse the collection pages](https://coolcode.ca/granttrail/collections/).

<!-- coolcode:guide -->
Search federal grant and contribution disclosures for a recipient, community, riding or agreement number. Try Halifax for local matches, Judo Canada for a recipient or solar for a topic. Each example starts a fresh search. Select a bar to search one collection or its title to browse locations. Press Enter in the search box to jump to matches. Narrow the results by collection or province. The four initial collections cover Canadian Heritage’s Sport Support Program and named streams, Accessibility Standards Canada, CanNor and PacifiCan. Open the federal record to check the reporting department’s wording. Recipient addresses locate the organization and can differ from where its work happens. An amendment gives a revised agreement value in Canadian dollars. Adding it to the original would double count funding.
<!-- /coolcode:guide -->

For business owners looking for support, [Program Shelf](https://coolcode.ca/programshelf/) lists programs and services recorded by ISED and directs visitors to the provider for current intake.

## Coverage and source

Uses the [Government of Canada grants and contributions dataset](https://open.canada.ca/data/en/dataset/432527ab-7aac-45b5-81d6-7597107a7013), under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). The DataStore provides the records from resource 1d15a62f-5656-49ad-8c88-f40ce689d831. Three departmental collections include all returned records for that reporting agency. For Canadian Heritage the collector searches the English program field for “Sport Support Program”. Agreement titles use French when the English title is absent. Search also includes operating names when available.

Counts refer to disclosed rows, including amendments. The departments identify original records with amendment number 0. Reported values are full agreement amounts, so the site gives no spending totals. Official links open the federal register’s current view for that reference. Earlier agreement values can be checked against the bulk dataset. Some records lack a riding, city or a descriptive title. Different government funding programs may share recipients. Other departments remain searchable in the [full federal register](https://search.open.canada.ca/grants/).

The manifest distinguishes the federal resource’s last modification date from the time CoolCode finished checking it. Search ordering uses the reported amendment date, or the start date when the former is missing. A location page is published for a recognized Canadian province or territory when that collection has five or more records with a recipient address there. All records remain searchable, including records with incomplete geography.

## Expand or customize

Edit `config/collections.json` to add a unique ID, title, scope explanation and DataStore filters with an `owner_org`. An optional `query` object searches the indicated federal DataStore fields. Choose disjoint collections so a record is included only once. Then run:

```sh
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
```

Commit the configuration and validated snapshots to publish. Prior successful editions are retained in Git. Weekly checks run Fridays at 15:23 UTC and can also be dispatched manually. A failed or partial refresh does not deploy or commit a changed edition. The collector checks pagination totals, duplicate source IDs, empty collections and source replacement during a fetch. The site builds offline from the last saved edition.

Search and filtering take place in the browser. Shared search links put selections in their URL fragment. No search history is stored by the tool. The pages link directly to the source and do not require a CoolCode account.
