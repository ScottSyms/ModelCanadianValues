# Federal (StatCan and Government of Canada) surveys of values, identity, trust, language attitudes and social attitudes, with Quebec and francophone breakdowns

Scope note: this covers sources outside what canvals already has (GSS Social Identity 2020 PUMF and WVS Wave 7 are excluded). How it was verified: StatCan's www150 domain returned HTTP 403 to automated fetches during this research, so catalogue and table pages on www150 could not be opened directly. Survey metadata and questionnaires came from the IMDB (www23.statcan.gc.ca), which was reachable. Table IDs and catalogue numbers that appear only in search-engine summaries of StatCan pages are marked "(search-summary)". Treat those as needing a check before ingestion.

Useful URL patterns (verified):
- IMDB survey record: `https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=<record number>`
- All cycles of a survey: `...p2SV.pl?Function=getInstanceList&Id=<instance id>`
- English questionnaire as full HTML: `https://www23.statcan.gc.ca/imdb/p3Instr.pl?Function=assembleInstr&lang=en&Item_Id=<id>`
- French questionnaire: `https://www23.statcan.gc.ca/imdb/p3Instr_f.pl?Function=assembleInstr&lang=fr&Item_Id=<id>`. Verified for SOLMP: the French VIT_Q05 text came back. The French pages give verbatim French wording, which canvals needs.

---

## Q1. Other GSS cycles (Social Identity 2003/2008/2013, GVP, Canadians at Work and Home, Family, Time Use, Victimization, Caregiving): which have PUMFs and values or attitude items?

### Takeaway
The best GSS addition is GSS Cycle 27 Social Identity 2013. Its PUMF is catalogue 89M0032X, with n = 27,695 respondents. Its questionnaire is item-for-item close to SI 2020: pride, belonging at local, city, province and Canada levels, shared values including "English and French as Canada's official languages", confidence in institutions, trust, and national symbols. Every recent GSS cycle has a PUMF under the umbrella catalogue 45-25-0001. Victimization/Canadians' Safety 2019 carries attitudes toward police and the justice system, and GVP 2023 carries civic participation.

### Cited Findings
**Social Identity series (IMDB record 5024).** Cycles listed on the instance page:
- 2020 (Cycle 35), 2013 (Cycle 27), 2012 (Cycle 27 pilot), 2008 (Cycle 22, "Social Networks") and 2003 (Cycle 17, "Social Engagement") — [IMDB instance list](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getInstanceList&Id=1285645)

**SI 2013 (Cycle 27)**
- Fieldwork ran 2013-06-03 to 2014-03-31 by CATI plus an electronic questionnaire, with a choice of French or English. The population is non-institutionalized persons aged 15+ in the 10 provinces — [IMDB SI 2013](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&Id=139605)
- The analytic file holds 27,695 respondents, with person weight WGHT_PER — [IMDB SI 2013](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&Id=139605)
- The PUMF is "General Social Survey: Social Identity, Public Use Microdata File", catalogue 89M0032X. Its user guide (2015) covers the 2013 cycle — [StatCan catalogue 89M0032X](https://www150.statcan.gc.ca/n1/en/catalogue/89M0032X) (search-summary; page returned 403). DLI copies of the documentation are hosted at [usask datalib gss27](https://datalib.usask.ca/dli/social/gss/gss27/doc/GSSC27EN_cbk.pdf).
- The English questionnaire is [5024_Q1_V3](https://www.statcan.gc.ca/eng/statistical-programs/instrument/5024_Q1_V3), an archived HTML page that was fetched. Verbatim fixed-response items found there:
  - **PRD_Q10:** "How proud are you to be Canadian?" Options: Very proud / Proud / Somewhat proud / Not very proud / Not proud at all / No opinion / Not a Canadian citizen.
  - **PRD_Q20 onward:** "How proud are you of Canada in each of the following: the way democracy works?" plus "its political influence in the world?" and further items.
  - **SBL_Q100–Q500:** "How would you describe your sense of belonging to your local community? / to your town or city? / to your province? / to Canada?" Options: Very strong / Somewhat strong / Somewhat weak / Very weak / No opinion.
  - **ANS_Q10–Q80:** "When you think of Canadian identity, how important is: the Canadian flag / the Canadian Charter of Rights and Freedoms / the national anthem / the RCMP / hockey?" Options: Very / Somewhat / Not very / Not at all important.
  - **ICI_Q50–Q60:** importance of arts and cultural institutions and of heritage sites to Canadian identity.
  - **SVR_Q10 onward:** "To what extent do you feel that Canadians share the following values?" The values are Human rights; Respect for the law; Gender equality; English and French as Canada's official languages; Ethnic and cultural diversity; Respect for Aboriginal culture. Options: To a great / moderate / small extent / Not at all.
  - **CII_Q10–Q60:** "How much confidence do you have in: the police / the justice system and courts / the school system / Federal Parliament / banks / major corporations / local merchants and business people / the Canadian media?" The scale runs 1 (No confidence at all) to 5 (A great deal of confidence).
  - **Other modules:** People can be trusted (PCT), Trust in people (TIP), Trust in neighbourhood people (TNP), Return of lost money (RLM), Discrimination (DIS), voting (VBR), political engagement (REP), and Language of respondent (LNR).

**SI 2020 (already in canvals; listed for comparability)**
- About 47,000 dwellings were sampled for the regular sample (20,000 completions expected) plus 40,000 dwellings for a visible-minority oversample (10,000 expected). Collection ran 2020-08-17 to 2021-02-07 — [IMDB SI 2020](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5024)

**GSS PUMF umbrella catalogue 45-25-0001.** Products listed (search-summary):
- GVP 2023 (documentation released 2026-04-22)
- Time Use 2022 (2025-03-12)
- Canadians' Safety (Victimization) 2019 (2023-09-29)
- Social Identity 2020 (2023-05-31)
- Caregiving and Care Receiving 2018 (2022-07-05)
- Cycle 31 Families 2017 (archived, 2020-05-27)

Source: [GSS PUMF 45-25-0001](https://www150.statcan.gc.ca/n1/en/catalogue/45250001). For the 2019 Victimization PUMF, territorial data were removed for confidentiality — [The Daily 2023-09-29](https://www150.statcan.gc.ca/daily-quotidien/230929/dq230929g-eng.htm) (search-summary).

**Older GSS PUMFs used their own catalogue numbers** (search-summary):
- 12M0022X: 2008 Social Networks — [catalogue](https://www150.statcan.gc.ca/n1/en/catalogue/12M0022X2010001)
- 12M0025X: 2011 Family — [catalogue](https://www150.statcan.gc.ca/n1/en/catalogue/12M0025X)
- 89M0033X: 2013 GVP — [usask GVP 2013 PUMF codebook](https://datalib.usask.ca/dli/social/gss/gss27/GSS27-GVP/doc/GSS_ESG_C27_GVP_PUMF_cbk_En.pdf)

**Canadians' Safety / Victimization (IMDB record 4504)**
- Its main objective is "to better understand how Canadians perceive crime and the justice system". It covers the provinces and territories, population 15+ — [IMDB 4504](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=4504)

**Canadians at Work and Home (IMDB record 5221, 2016)**
- Its mandate is "to explore people's views about work, home, leisure and well-being". Data were released 2017-11-14. The sample was stratified with separate CMA strata including Montréal and Québec City — [IMDB 5221](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5221)

**Survey on Giving, Volunteering and Participating 2023 (IMDB record 4430)**
- Population 15+ excluding the territories. It is a partnership including Canadian Heritage. It oversamples population groups and stratifies by province. Data were released 2025-06-23 — [IMDB 4430](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=4430)

### Inferences
- SI 2013 (89M0032X) is the single highest-value GSS addition. It gives a second time point for the same pride, belonging, shared-values and confidence items, so canvals could test temporal drift (2013 vs 2020). Its n of about 27.7k supports Quebec and language subgroups via the province and language variables (LNR block).
- The 2003 (Social Engagement) and 2008 (Social Networks) cycles also carry trust and belonging items. They are pre-2010 and lower priority.
- Victimization 2014 and 2019 PUMFs likely carry Likert-type confidence-in-police and courts items useful for a justice and attitudes domain. The exact item wording was not pulled.
- The Families, Time Use and Caregiving cycles are mostly behavioural. Any attitudinal items are incidental (for example, life satisfaction), so they are low priority for values scoring.

### Gaps
- I could not open the 45-25-0001 index (HTTP 403), so the full list of PUMFs (for example whether Canadians at Work and Home 2016 or Victimization 2014 PUMFs exist) is unconfirmed.
- I did not extract verbatim confidence-in-police or justice items from the Victimization questionnaire, or values items from Canadians at Work and Home 2016.
- I did not check whether the SI 2013 PUMF keeps a first-official-language or mother-tongue variable at full detail. The variable list exists in the usask codebook (link above).

---

## Q2. Canadian Social Survey (CSS, 2020–2025 waves): trust, belonging, quality of life, discrimination; tables by province and language

### Takeaway
The CSS (IMDB record 5354) is a quarterly, roughly 20-minute, bilingual EQ/CATI survey. About 30,000 dwellings are sampled per wave, one person aged 15+, across the 10 provinces. Waves run from 2020/21 to Q2 2025. It produces many 45-10-xxxx tables with province (and so Quebec) breakdowns on belonging, pride and trust. I found no CSS PUMF, and no table confirmed to break these items down by first official language spoken.

### Cited Findings
- **Design:** quarterly, population 15+ off-reserve in the 10 provinces. Each wave samples a stratified 30,000 dwellings (stratified by province and household size), one person per dwelling. Respondents can choose French or English and no proxies are allowed. Q2 2025 collection ran 2025-04-25 to 2025-06-16 — [IMDB CSS 5354](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5354)
- **Waves listed on the IMDB:** all quarters of 2020/2021; Q1–Q3 2022; Q4 2022; Q2, Q3 and Q4 2023; Q1–Q4 2024; Q1 and Q2 2025 — [IMDB CSS instance list](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getInstanceList&Id=1570726)
- **The questionnaire index for the latest wave** is [CSS questionnaires](https://www23.statcan.gc.ca/imdb/p3Instr.pl?Function=getInstrumentList&Item_Id=1559624&UL=1V&).
- **2024 wave topics** (search-summary):
  - Quality of Life, Health and Compassionate Communities (Jan–Mar 2024)
  - Quality of Life, Health and Impacts of Rising Prices (Apr–Jun 2024)
  - Quality of Life, Health and Housing Costs (Aug–Sep 2024)
  - Quality of Life, Housing and Trust (Oct–Dec 2024), which asks about "quality of life; health; trust; discrimination; and housing"
  - Sources: [CSS-QLHT](https://www.statcan.gc.ca/en/survey/household/5354-QLHT); [CSS-QLHCC](https://www.statcan.gc.ca/en/survey/household/5354-QLHCC); other wave pages such as [CSS-QLVHCT](https://www.statcan.gc.ca/en/survey/household/5354-QLVHCT) and [CSS-QLRET](https://www.statcan.gc.ca/en/survey/household/5354-QLRET)
- **Pride and belonging 2025:** the Q2 2025 wave is "Quality of Life, Climate Change and Trust", compared against the 2022 "Well-being, Shared Values and Trust" wave and the fall 2024 wave. The items are "How proud are you to be Canadian?" and "How would you describe your sense of belonging to Canada?" — [StatCan, Proud to be Canadian 2025](https://www.statcan.gc.ca/o1/en/app/8491-proud-be-canadian-pride-and-sense-belonging-2025)
  - Quebec had the lowest pride (72% proud or very proud) and the lowest belonging (78% strong), with belonging up 15 points from spring 2022 — same source.
  - Nationally, 83% reported a strong sense of belonging to Canada in spring 2025, up from 72% in spring 2022 — [The Daily 2025-09-10](https://www150.statcan.gc.ca/n1/daily-quotidien/250910/dq250910b-eng.htm) (search-summary)
- **Table IDs reported in StatCan Daily table lists** (search-summary; not opened):
  - 45-10-0052-01: sense of belonging to local community, by gender and province
  - 45-10-0098-01: general trust in people, by gender and province
  - 45-10-0099-01: general trust by gender and other sociodemographic characteristics
  - 45-10-0077-01 and 45-10-0078-01: sense of belonging to Canada, by gender and region, and by sociodemographic characteristics such as age and immigrant status
  - Sources: [The Daily 2025-02-19 tables](https://www150.statcan.gc.ca/n1/daily-quotidien/250219/dq250219f-cansim-eng.htm); [The Daily 2024-11-19 tables](https://www150.statcan.gc.ca/n1/daily-quotidien/241119/dq241119f-cansim-eng.htm); [StatCan quality-of-life hub, society](https://www.statcan.gc.ca/hub-carrefour/quality-life-qualite-vie/society-societe/index-eng.htm)
- **Local belonging, pooled 2021–2022 waves:** 47% overall, with Newfoundland and Labrador highest (55%) and Ontario lowest (45%) — [The Daily 2022-08-19 table](https://www150.statcan.gc.ca/n1/daily-quotidien/220819/t001b-eng.htm) (search-summary)
- **Framing and mode effects:** a StatCan methods study compared life-satisfaction framing and mode effects across the GSS, CCHS and three CSS waves — [Economic and Social Reports 36-28-0001 2023001/00003](https://www150.statcan.gc.ca/n1/pub/36-28-0001/2023001/article/00003-eng.htm) (search-summary)

### Inferences
- The CSS offers the best repeated weighted-percentage targets with a province = Quebec split (pride, belonging to Canada and to the local community, generalized trust, confidence in institutions, life satisfaction). The table route fits canvals' "published weighted percentages" pathway.
- The "Well-being, Shared Values and Trust" wave (Q2 2022) is the most values-dense CSS wave and should be prioritized. Its questionnaire is reachable from the CSS instance list (Id 1487377).
- With no PUMF found, francophone and anglophone (as opposed to Quebec) splits would need a custom tabulation or RDC access.

### Gaps
- I could not confirm whether any 45-10 CSS table includes "first official language spoken" or "mother tongue" as a dimension. All table pages on www150 returned 403.
- I did not verify a CSS PUMF; none appeared in search results. The access mode (RDC vs custom tab) is unverified.
- I did not pull verbatim CSS questionnaire wording for the 2022 Shared Values wave (the list of values asked).

---

## Q3. Survey on the Official Language Minority Population (SOLMP 2022) and Survey on the Vitality of Official-Language Minorities (SVOLM 2006)

### Takeaway
SOLMP 2022 (IMDB record 5355) is the definitive federal source on the identity and attitudes of anglophone Quebecers and francophones outside Quebec. About 30,000 people responded (53.4% response rate). It has a full "Sense of belonging and subjective vitality" (VIT) module of fixed-response Likert items, with verbatim bilingual wording on the IMDB. SVOLM 2006 (record 5099) is its predecessor. Neither appears to have a PUMF; SOLMP is accessible to approved researchers (RDC).

### Cited Findings
**SOLMP design and sample**
- It is a postcensal survey (sampled from 2021 Census respondents), conducted with Canadian Heritage. It covers adults 18+ in the official-language minority (English in Quebec, French elsewhere) plus a child component. Collection ran 2022-05-16 to 2022-12-16 — [IMDB SOLMP 5355](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5355)
- About 59,000 people were selected. About 30,000 completed, a 53.4% response rate (adults 50.9%, children 55.9%). Quebec was split into six sampling regions, Ontario five and New Brunswick three. Adults were stratified by language group, with extra Montréal strata — [IMDB SOLMP 5355](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5355)
- **Questionnaires:** [English HTML](https://www23.statcan.gc.ca/imdb/p3Instr.pl?Function=assembleInstr&lang=en&Item_Id=1393562); [French HTML](https://www23.statcan.gc.ca/imdb/p3Instr_f.pl?Function=assembleInstr&lang=fr&Item_Id=1393562); [instrument list](https://www23.statcan.gc.ca/imdb/p3Instr.pl?Function=getInstrumentList&Item_Id=1393562&UL=1V&)
- **Modules:** Sense of belonging and subjective vitality (VIT), Civic participation (CIV), Language use in the public sphere (PUB), Government (GOV), Justice (JUS), Health (HLT), Immigrant services (IMS), Art, culture and media (ACM), Labour market (LAB) and others — [SOLMP EN questionnaire](https://www23.statcan.gc.ca/imdb/p3Instr.pl?Function=assembleInstr&lang=en&Item_Id=1393562)

**SOLMP verbatim items (English; French counterparts are on the _f.pl page)**
- **VIT_Q05:** "Based on your life experience, do you identify with the [English/French]-speaking or [anglophone/francophone] group and/or the [French/English]-speaking or [francophone/anglophone] group?" Options: only / mainly own group / both equally / mainly other / only other / neither.
  - French: "En vous fondant sur votre vécu, à quel groupe, parmi celui d'expression [anglaise/française] ou [anglophone/francophone] et celui d'expression [française/anglaise] ou [francophone/anglophone], vous identifiez-vous?" — [SOLMP FR questionnaire](https://www23.statcan.gc.ca/imdb/p3Instr_f.pl?Function=assembleInstr&lang=fr&Item_Id=1393562)
- **VIT_Q10A–D:** "Indicate how well each of the statements below fits you, in the context of your local [English/French] community (outside of your family)". The statements:
  - "You want to speak up for the linguistic rights of the [English/French] community"
  - "You have positive relationships with other members…"
  - "You promote the importance of education in [English/French]"
  - "You are proud to speak [English/French]"
  - Options: Strongly agree to Strongly disagree (5 points) plus Not applicable.
- **VIT_Q15A–B:** frequency of participating in events and of requesting service in the minority language (Always to Never).
- **VIT_Q20A–B:** "How important is it to you that your children be able to speak each of the official languages?" (Very important to Not at all important).
- **VIT_Q25A–F:** perceived presence ("vitality") of the language at age 15 in businesses, signage, media, community organizations and schools (Very strong to Very weak).
- **LSK_Q45:** "In the past five years, have you experienced any unfair treatment or discrimination… based on your use of [English/French]?" (Yes/No).
- All of the above are from [SOLMP EN questionnaire](https://www23.statcan.gc.ca/imdb/p3Instr.pl?Function=assembleInstr&lang=en&Item_Id=1393562).

**SOLMP results and products**
- 25% of the official-language-minority adult population reported discrimination based on minority-language use in the past 5 years — [StatCan, Results of the 2022 SOLMP](https://www.statcan.gc.ca/o1/en/app/7535-results-2022-survey-official-language-minority-population) (search-summary)
- The main report, "Situation of English-speaking populations in Quebec and French-speaking populations in Canada outside Quebec", was released 2024-12-16 — [89-657-X2024008](https://www150.statcan.gc.ca/n1/pub/89-657-x/89-657-x2024008-eng.htm) (search-summary)
- Further releases: a user guide (2025 revisions, released 2025-11-14), data tables (for example 2025-03-18, importance of minority-language health services), and a 2026 research note in 89-657-X2026004 — [SOLMP results page](https://www.statcan.gc.ca/o1/en/app/7535-results-2022-survey-official-language-minority-population); [89-657-x2026004](https://www150.statcan.gc.ca/n1/pub/89-657-x/89-657-x2026004-eng.pdf) (search-summary)
- **Access:** described as available to researchers with approved projects — [U of T research data page](https://research.utoronto.ca/node/2191) (search-summary)

**SVOLM 2006 (record 5099)**
- It was requested by the Official Languages Branch of the Privy Council Office. It covers anglophones in Quebec and francophones outside Quebec (adults 18+ plus children), sampled from 2006 Census long-form respondents. Collection was in autumn 2006, interviews took about 40 minutes, and data were released 2007-12-11. It is inactive and was run once — [IMDB SVOLM 5099](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5099)

### Inferences
- SOLMP is the strongest candidate for scoring "minority-language identity" personas (anglo-Quebecer, Franco-Ontarian, Acadian). Items are fixed-response with verbatim EN/FR wording. Because the respondent pool is only the minority population, it cannot by itself give francophone-Quebec majority distributions.
- No SOLMP PUMF was found; access is likely RDC only. Published 89-657-X tables and the 2024 report give weighted percentages for some VIT items.
- SVOLM 2006 has many of the same subjective-vitality constructs (the SOLMP was explicitly designed to measure change since SVOLM). That gives a 2006 vs 2022 comparison, but it is pre-2010.

### Gaps
- I did not verify SOLMP table numbers or whether VIT-item percentages (for example "proud to speak French") are published by province.
- I did not confirm SVOLM sample size, response rate or access mode (PUMF vs RDC).

---

## Q4. Census and StatCan language data relevant to identity

### Takeaway
The Census language variables (first official language spoken, knowledge of official languages, mother tongue, home language) contain no attitudinal items. They matter to canvals only as subgroup definitions and as the sampling frame for SOLMP and SVOLM.

### Cited Findings
- SOLMP and SVOLM samples are drawn from Census respondents using the mother tongue, knowledge of official languages and home-language questions — [IMDB SVOLM 5099](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5099); [IMDB SOLMP 5355](https://www23.statcan.gc.ca/imdb/p2SV.pl?Function=getSurvey&SDDS=5355)

### Inferences
- Census counts (for example via the 2016 Census PUMF [98M0002X](https://www150.statcan.gc.ca/n1/en/catalogue/98M0002X), search-summary) are useful for post-stratifying LLM persona mixes. They are not usable as answer distributions.

### Gaps
- None material; I did not survey individual Census tables.

---

## Q5. Canadian Heritage, Commissioner of Official Languages, IRCC, Elections Canada, PCO public opinion research (POR), and how to search the LAC POR archive

### Takeaway
The federal POR archive at Library and Archives Canada is a rich source of bilingual questionnaires with banner tables. Two series stand out:
- **Canadian Heritage, Study on the Appreciation and Perception of Canada's Official Languages:** a series since 2002. The 2022 wave has n = 5,020, with Quebec n = 1,156 and a fully bilingual questionnaire appendix.
- **Commissioner of Official Languages five-year tracking survey:** 2006, 2016, 2021 and 2026 editions.

Caveat: most recent POR waves use opt-in online panels (non-probability), and their results are reported as top-line or banner percentages rather than as microdata.

### Cited Findings
**How to search the POR archive**
- LAC's "Search POR reports" tool covers finished reports that departments contracted and deposited. You can search by department, title keyword, year, POR registration number or supplier, and there are quick links for the last 30 days or last 6 months. It holds digital reports contracted after 2006-08-01, with limited pre-2006 coverage; print reports are in LAC's Aurora catalogue. Reports before 2014-08-14 may exist in only one official language. Internal and syndicated research is excluded — [LAC Search POR reports](https://www.canada.ca/en/library-archives/services/government/public-opinion-research/search-por-reports.html); [LAC help with search](https://www.canada.ca/en/library-archives/services/government/public-opinion-research/help-with-search.html)
- Archived report HTML sits under `epe.lac-bac.gc.ca/100/200/301/pwgsc-tpsgc/por-ef/<department>/<year>/<POR#>/`, and PDFs are mirrored on publications.gc.ca (for example `collections/collection_2023/pch/CH14-57-2023-eng.pdf`) — [example report](https://epe.lac-bac.gc.ca/100/200/301/pwgsc-tpsgc/por-ef/canadian_heritage/2023/047-22-e/POR047-22-Report.htm)
  - Practical note: both domains put up a JavaScript "archived content" interstitial. For scripted retrieval, sending the cookie `disclaimed=1` returned the full epe.lac-bac HTML report (tested). The publications.gc.ca PDFs remained blocked by the interstitial.
- PSPC publishes Annual Reports on Government of Canada POR Activities, which list all contracted POR by department — [24th Annual Report](https://www.canada.ca/en/public-services-procurement/services/communication/public-opinion-research/24th-annual-report.html)

**Canadian Heritage, Study on the Appreciation and Perception of Canada's Official Languages (POR 047-22)**
- Supplier Environics. Online opt-in panel, n = 5,020 adults 18+, fieldwork 2022-10-20 to 2022-11-02. Completes by region: BC 671, AB 574, MB/SK 337, ON 1,930, QC 1,156, Atlantic 337, territories 15. Non-probability, so no margin of error. Tracking questions are reused from previous waves. "Since 2002" Canadian Heritage has run "an ongoing series of surveys" on official-languages appreciation. Detailed banner tables are in a separate document — [POR 047-22 report](https://epe.lac-bac.gc.ca/100/200/301/pwgsc-tpsgc/por-ef/canadian_heritage/2023/047-22-e/POR047-22-Report.htm); [publications.gc.ca CH14-57-2023](https://publications.gc.ca/collections/collection_2023/pch/CH14-57-2023-eng.pdf)
- **Questionnaire:** Appendix B has bilingual wording, a 0–10 "totally disagree" to "totally agree" battery (Q7–23). Verbatim examples:
  - "The future of French in Canada is threatened. / L'avenir du français au Canada est menacé."
  - "The future of French in Quebec is threatened. / L'avenir du français au Québec est menacé."
  - "The Government of Canada's official languages policy supports national unity. / La politique sur les langues officielles du gouvernement du Canada renforce l'unité nationale."
  - "All high school graduates should have a working knowledge of English and French."
  - "Linguistic duality in Canada is, for you, a source of cultural enrichment."
  - "In Canada, relationships between Francophones and Anglophones are more positive today than they were 10 years ago."
  - Source: same report.
- **Results by main official language:** agreement that the future of French in Canada is threatened was 83% among French speakers vs 30% among English speakers, and for French in Quebec 78% vs 21%. Overall, 77% agree that knowing both languages improves job chances, and 68% that language rights are as important as other Charter rights. 38% of English speakers and 6% of French speakers do not speak the other language at all — same report.
- **Earlier general-population waves:** 2012 and 2018 are referenced in the 2019 report — [2019 Heritage OLMC report](https://epe.lac-bac.gc.ca/100/200/301/pwgsc-tpsgc/por-ef/canadian_heritage/2020/013-19-e/2019_Heritage_OLMC_Report-EN.html) (search-summary)

**Canadian Heritage, Survey of Official Language Minority Communities (POR 120-23)**
- Supplier Vox Pop Labs. Web survey of 2,726 minority-language Canadians, fieldwork 2024-02-09 to 2024-03-05. Estimates are post-stratified separately for English-speaking Quebecers and Francophones outside Quebec. Appendices A and B are the two questionnaires. Scales are 0–10 (agree, importance, belonging, confidence) with documented collapsing rules (8–10 = strongly agree, and so on).
- Example item, Q15: "How would you describe your sense of belonging to the Anglophone community in your region?" (0 = Very weak to 10 = Very strong).
- Sources: [POR 120-23 report](https://epe.bac-lac.gc.ca/100/200/301/pwgsc-tpsgc/por-ef/canadian_heritage/2024/120-23-e/POR120-23-report.html); [CH14-48-2024](https://publications.gc.ca/collections/collection_2024/pch/CH14-48-2024-eng.pdf)

**Commissioner of Official Languages (OCOL) five-year tracking survey** (search-summaries; PDFs not opened)
- **2021:** September–October 2021, 1,507 by telephone plus 1,500 by online panel — [SF31-153-2021](https://publications.gc.ca/collections/collection_2022/clo-ocol/SF31-153-2021-eng.pdf)
  - Support for the Official Languages Act's objectives was 95% in Quebec vs 78% in Manitoba/Saskatchewan. 98% of French speakers vs 78% of English speakers said the prime minister should be bilingual — [CTV Montreal](https://montreal.ctvnews.ca/support-for-bilingualism-objectives-in-official-languages-act-strongest-in-quebec-survey-1.5794810)
- **2026 edition:** final report delivered 2026-09-11, same method and a very similar questionnaire to 2021 — [SF31-153-2026](https://publications.gc.ca/collections/collection_2026/clo-ocol/SF31-153-2026-eng.pdf)
- **2006 Decima survey:** support strongest in Quebec (91%) and Atlantic Canada (77%) — [SF31-161-2006](https://publications.gc.ca/collections/collection_2023/clo-ocol/SF31-161-2006-eng.pdf)
- **"Building Bridges" (2024):** OCOL study of English-speaking Quebecers' attitudes to French and bilingualism, drawing on 2021–22 POR — [OCOL Building Bridges](https://www.clo-ocol.gc.ca/en/publications/studies-other-reports/2024/building-bridges)

**Elections Canada, National Electors Study** (search-summaries)
- **2019 (GE43):** a longitudinal online survey of electors (waves W1, W2, W3a, W3b plus a pre-screen) from June to December 2019, plus focus groups. Suppliers Phoenix SPI and Advanis. Reuses 2015 items for trend comparison. Youth and on-reserve First Nations targets were missed — [NES 2019 methodological report](https://epe.lac-bac.gc.ca/100/200/301/pwgsc-tpsgc/por-ef/elections_canada/2020/2020-10-e/rep2_e.html); [SE3-114-1-2020 EN](https://publications.gc.ca/collections/collection_2020/elections/SE3-114-1-2020-eng.pdf) / [FR](https://publications.gc.ca/collections/collection_2020/elections/SE3-114-1-2020-fra.pdf)
- **2021 (GE44):** a follow-up NES; the Report on Voter Experience is dated September 2022 — [SE3-114-2-2022](https://publications.gc.ca/collections/collection_2023/elections/SE3-114-2-2022-1-eng.pdf); [Part 1 quantitative findings](https://epe.lac-bac.gc.ca/100/200/301/pwgsc-tpsgc/por-ef/elections_canada/2022/2022-10-e/p3_e.html)

### Inferences
- The Canadian Heritage 2022 battery is close to ideal for canvals:
  - verbatim EN/FR wording of attitude statements about French vitality, bilingualism and national unity
  - Quebec n of about 1,156 and a French/English main-official-language split
  - top-line percentages in the report, with full banner tables in a separate deliverable that may need to be requested from Canadian Heritage or LAC
  - Its 0–10 scale needs binning, using the report's own collapsed categories.
- Two caveats on the OCOL and CH series: the online-panel waves are non-probability samples, so canvals should flag them as lower-quality ground truth than StatCan probability samples. The OCOL 2021 and 2026 editions have a telephone (probability) component.
- The Elections Canada NES is mostly about electoral administration and attitudes (trust in elections, voting process). It has some democracy and trust items, but the Canadian Election Study (academic) is the better source for values. The NES questionnaires are in the methodological report appendices.

### Gaps
- I did not search the IRCC POR (immigration attitudes tracking), PCO POR, or other trust-in-government tracking. Use the LAC POR search with department = "Immigration, Refugees and Citizenship Canada" or "Privy Council Office" and keywords "attitudes", "tracking" or "values".
- I could not open the OCOL 2021 and 2026 PDFs (publications.gc.ca interstitial). Verbatim wording and sample by region are unverified beyond the press summaries.
- I did not verify whether Canadian Heritage banner tables are posted publicly.
- I did not extract NES item wording.

---

## Q6. CCHS and other surveys with sense-of-belonging items by province; Canada–US comparable items

### Takeaway
The CCHS asks "How would you describe your sense of belonging to your local community?" (4-point scale) every year, with provincial estimates. This is the same item as GSS SBL_Q100 and the CSS local-belonging item. Quebec has historically been lowest: 54% strong in 2005. I found no federal survey designed for Canada–US comparability on values.

### Cited Findings
- **CCHS item:** "How would you describe your sense of belonging to your local community? Would you say it is…? Very strong / Somewhat strong / Somewhat weak / Very weak." In 2005, Quebec residents were least likely to feel connected (54% strong) vs Saskatchewan 73% and BC 69%. Nationally, strong belonging rose from 58% (2000/01) to 64% (2005) — [StatCan 82-229-X community belonging](https://www150.statcan.gc.ca/n1/pub/82-229-x/2009001/envir/cob-eng.htm) (search-summary)
- **Census-tract belonging:** a 2021 StatCan methods paper estimated belonging at census-tract level from pooled 2016–2019 CCHS — [11-633-X2021007](https://www150.statcan.gc.ca/n1/pub/11-633-x/11-633-x2021007-eng.htm) (search-summary)
- **Same item across surveys:** GSS SI 2013 uses the identical wording and options (SBL_Q100) — [5024_Q1_V3](https://www.statcan.gc.ca/eng/statistical-programs/instrument/5024_Q1_V3)
- **IRCC literature review** on sense of belonging (federal) — [IRCC](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/reports-statistics/research/sense-belonging-literature-review.html) (search-summary)

### Inferences
- Local community belonging is the most harmonized federal values-adjacent item (CCHS annually, GSS SI, CSS). It is a good calibration item for checking whether an LLM reproduces the known Quebec-lower pattern.
- CCHS PUMFs (annual and 2-year) exist under the health PUMF programme. Whether recent CCHS PUMFs keep the belonging item and a language variable was not verified.

### Gaps
- I could not verify table 13-10-0096-01 ("Health characteristics, annual estimates", believed to include community belonging by province) because the page returned 403. Its contents and current years are unconfirmed.
- I found no federal Canada–US harmonized values survey. Cross-national comparability for values comes through WVS (already in canvals) and ISSP (not federal); StatCan itself does not field US-comparable values items.
