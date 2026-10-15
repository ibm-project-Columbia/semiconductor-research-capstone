# Account-dependent work — credentials are not collected in this report

## Required to connect the IBM product

1. **IBM watsonx.ai**: IBM Cloud account, authorized API key, project ID, regional service URL and model access. Needed for authenticated inference and live agent evaluation. Local data validation does not require this account. [IBM authentication](https://www.ibm.com/docs/en/watsonx/saas?topic=resources-credentials-programmatic-access), [API reference](https://cloud.ibm.com/docs/apis/watsonx-ai).
2. **IBM watsonx Orchestrate**, if used for agent coordination: an enabled instance, service instance URL and permitted API credentials. Needed to deploy and test tools/agents in the actual tenant. [Endpoint documentation](https://www.ibm.com/docs/en/watsonx/watson-orchestrate/base?topic=api-getting-endpoint).

## Required before commercial market-data use

3. **A licensed market-data provider** with historical adjusted/unadjusted bars and corporate actions, an account/API key and contractual permissions for the intended application. Needed for a second full-history validation source and permitted commercial display/redistribution. A free developer tier or successful public download does not establish these rights. Request written confirmation of derived-data, caching, display, redistribution and exchange entitlements. Alpaca is an evaluation candidate, not an already licensed vendor. [Market-data documentation](https://docs.alpaca.markets/us/docs/about-market-data-api).

## Optional, depending on scope

4. Institutional news/event feed account for comprehensive first-public-release timing at scale. Public issuer press releases remain an alternative; an account is **not inherently required** to inspect them. Until first-release timing is established, the supported event definition is conservative SEC filing availability.
5. Cloud deployment account only if persistent hosted operation is needed. The installed desktop heartbeat is local monitoring and does not establish a production SLA.

SEC public APIs, issuer financial reports, the current local EDA and public GitHub examples do not require new accounts. Never paste API secrets into chat, source files or a data package. Configure them privately through environment variables or an approved secret store.

# Public verification limitations — these are NOT account requirements

- Original-document downloads did not cover every indexed filing; HTTP failures are logged.
- Strict PP&E-only capital expenditure remains distinct from spending on productive assets or other asset classes; do not impute zeros or rename a broader concept.
- Early SYNA calendar-context bridges and cross-document concept bridges retain review flags. Arithmetic checks do not prove accounting comparability.
- Differences between historical fact versions are revision candidates, not automatically certified restatements.
- First SEC acceptance is not necessarily first public earnings release. Current filing-mode events use the next observed trading session conservatively.
- Source-format agreement uses the same underlying issuer disclosure. It is not independent economic verification.
- Publicly reachable document mirrors and market data have not been certified for commercial redistribution.
