# Academic and cross-national survey programs with Canadian (and Quebec/francophone) samples usable for canvals Track A / Track B

Scope note: WVS Wave 7 (Canada 2020, US 2017) and the Environics/AmericasBarometer 2019 and 2025 *reports* are already in the project. They come up below only where this research adds something new: WVS microdata subsample variables, and LAPOP *microdata* access as distinct from the reports. Research date: 2026-12-03. Where this note says a dataset was "verified via Dataverse API", the Harvard Dataverse or Borealis JSON metadata endpoint was queried directly. That metadata gives the license, the file list and whether each file is restricted.

---

## 1. Canadian Election Study (2015, 2019, 2021, 2025): design, French questionnaires, Quebec samples, values batteries, access

### Takeaway
All four recent CES releases are public microdata under CC BY-NC 4.0 on Harvard Dataverse and Borealis/Odesi. Each is a large online Leger or Qualtrics panel with a quota of 80% French within Quebec and an answer-language variable. The codebooks print every item in English and French side by side. The post-election "Democracy Checkup" block carries a stable values battery: traditional family values, newer lifestyles, equal rights, immigrants fitting in, immigrants taking jobs, women at home, bilingualism, abortion, standard of living, private-sector jobs, blaming oneself, and social trust. Quebec sovereignty and religiosity are asked in the campaign wave. This makes the CES the single best Track A source with French verbatims and Quebec-francophone subsetting.

### Cited Findings
**Releases, sample sizes, DOIs**
- C-Dem lists the CES datasets: 2019 online survey (N=37,822; Odesi doi:10.5683/SP3/ZRKSXR; Dataverse doi:10.7910/DVN/DUS88V); 2019 phone survey (N=4,021; Dataverse doi:10.7910/DVN/8RHLG1); 2021 (N=20,968; Odesi doi:10.5683/SP3/MMXTFC; Dataverse doi:10.7910/DVN/XBZHKC); 2025 (N=20,180). The C-Dem page still said the 2025 release was due in spring 2026 — [C-Dem Datasets](https://c-dem.ca/datasets/)
- The 2025 CES is now published. Harvard Dataverse doi:10.7910/DVN/2YAQ8D was released 2026-05-29, with files "2025 Canadian Election Study Technical Report and Codebook v1.pdf" and "2025 Canadian Election Study v1.dta". Borealis/Odesi doi:10.5683/SP4/SSIISF was released 2026-10-27 with .tab and .zip files, distributed by CORA. Both are CC BY-NC 4.0 and no file is restricted (verified via Dataverse API) — [Harvard Dataverse 2025 CES](https://doi.org/10.7910/DVN/2YAQ8D); [Borealis 2025 CES](https://doi.org/10.5683/SP4/SSIISF)
- The 2015 CES is on Borealis at doi:10.5683/SP3/MT9Q6M, produced by York University's Institute for Social Research with PIs including Patrick Fournier and Fred Cutler. It has "4 waves… CPS is the Campaign Period Survey (by telephone), PES is the Post-Election Survey (by telephone), MBS is the Mailback Survey, and WEB is the final Web-based survey." Files include English and French web questionnaires for the CPS and PES (CES15_CPS_Web_-_French.docx, CES15_PES_Web_-_French.docx) and a French mailback questionnaire (CES15_MBS_mailback-fre.pdf). License CC BY-NC 4.0 (verified via Dataverse API) — [Borealis CES 2015](https://doi.org/10.5683/SP3/MT9Q6M)
- The 2019, 2021 and 2025 Harvard Dataverse records are all licensed CC BY-NC 4.0, with every file unrestricted. The 2019 phone record includes separate EN and FR campaign and post-election questionnaires, e.g. "2019 Canadian Election Study - Phone Survey Campaign Period Survey FR v2.pdf". The 2021 record includes the technical report and codebook, the .tab data, and the Qualtrics .qsf survey files for both the CPS and PES (verified via Dataverse API) — [CES 2021 Dataverse](https://doi.org/10.7910/DVN/XBZHKC); [CES 2019 online](https://doi.org/10.7910/DVN/DUS88V); [CES 2019 phone](https://doi.org/10.7910/DVN/8RHLG1)
- The 2019 online and phone survey data and documentation are "available free" from Harvard Dataverse — [Western University news](https://mediarelations.uwo.ca/2020/05/08/largest-ever-data-collection-canadian-federal-election/)

**Design and Quebec/French handling**
- 2019 phone survey: Advanis, n=4,021, dual-frame RDD, with regional quotas of 20% each across Atlantic, Quebec, Ontario, Prairies and BC. 2019 online survey: n=37,822 on Qualtrics, stratified by region. Language quotas: "80 per cent French and 20 per cent English" within Quebec, 10% French in Atlantic Canada, 10% French nationally. The 2019 post-election waves included CSES Module 5 — [Stephenson et al., CJPS 2020](https://www.cambridge.org/core/journals/canadian-journal-of-political-science-revue-canadienne-de-science-politique/article/measuring-preferences-and-behaviours-in-the-2019-canadian-election-study/540E739DF7F62AD882A5812DD0E0BF2D)
- 2021 CES (from the codebook PDF on Dataverse): online, "Languages English and French". Campaign Period Survey Aug 17 – Sep 19, 2021, 20,968 interviews; post-election survey Sep 23 – Oct 4, 2021, 15,069 interviews; 1,062 variables. Sample came from the Leger Opinion panel. Regional quotas were Atlantic 7%, Quebec 23%, Ontario 38%, West 32%, with the same 80% French / 20% English target within Quebec. Weights are cps21_weight_general_all/restricted and pes21_weight_general_all/restricted, raked on province, gender, age and education. The language variable `Q_Language & UserLanguage` is defined as "the respondent answered the Campaign Period Survey in. 'EN' is English, 'FR-CA' is French." Mother tongue is captured in cps21_language_1…18 — [CES 2021 Technical Report and Codebook v2](https://doi.org/10.7910/DVN/XBZHKC)
- 2025 CES (from the technical report on Dataverse): Campaign Period Survey Mar 24 – Apr 28, 2025, 20,180 interviews; post-election survey Apr 29 – May 13, 2025, 14,075 interviews; 1,440 variables; English and French; Leger Opinion panel. The language quota is again 80% French / 20% English within Quebec, 10% French in Atlantic Canada and 10% French nationally — [CES 2025 Technical Report and Codebook v1](https://doi.org/10.7910/DVN/2YAQ8D)

**Values items, verbatim EN/FR (2021 codebook; the 2025 codebook has the same variable stems, pes25_*)**
- `pes21_famvalues`: "This country would have many fewer problems if there was more emphasis on traditional family values." / "Il y aurait moins de problèmes dans ce pays si on accordait plus d'importance aux valeurs familiales traditionnelles." The scale is Strongly disagree … Strongly agree (5 points) plus DK/PNA. — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- `pes21_newerlife`: "Newer lifestyles are contributing to the breakdown of our society." / "Les nouveaux modes de vie contribuent à la dégradation de notre société." 5-point agree scale — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- `pes21_equalrights`: "We have gone too far in pushing equal rights in this country." / "On est allé trop loin dans la promotion des droits égaux dans ce pays." — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- `pes21_bilingualism`: "We have gone too far in pushing bilingualism in Canada." / "Nous sommes allés trop loin dans la promotion du bilinguisme au Canada." — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- `pes21_fitin`: "Too many recent immigrants just don't want to fit in to Canadian society." `pes21_immigjobs`: "Immigrants take jobs away from other Canadians." / "Les immigrants enlèvent des emplois aux autres Canadiens." — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- `pes21_abort2`: "Should abortion be banned?" Yes / In some circumstances / No. `pes21_conversion_the` asks whether conversion therapy on LGBTQ minors should be legal or illegal — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- Economic and market items: `pes21_privjobs` "The government should leave it entirely to the private sector to create jobs." `pes21_blame` "People who don't get ahead should blame themselves, not the system." `pes21_stdofliving` "The government should: See to it that everyone has a decent standard of living / Leave people to get ahead on their own." `pes21_trade` asks about international trade — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- `pes21_trust`: "Generally speaking would you say that most people can be trusted, or that you need to be very careful when dealing with people?" / "En général, diriez-vous qu'on peut faire confiance à la plupart des gens…" — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- `cps21_quebec_sov`: "Are you very favourable, somewhat favourable, somewhat opposed, or very opposed to Quebec sovereignty, that is Quebec is no longer a part of Canada?" / "Êtes-vous très favorable, plutôt favorable, plutôt opposé(e) ou très opposé(e) à la souveraineté du Québec…". 4 points plus DK — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- Religion: `cps21_religion` (affiliation) and `cps21_rel_imp` "In your life, you would say religion is:" / "Dans votre vie, diriez-vous que la religion est:". The campaign wave also asks about immigration levels: "More immigrants / Fewer immigrants / About the same number" — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- Other 2021 PES modules listed in the table of contents: Indigenous Resentment Scale, CSES Canadian Identity, Representation by women, Populism, Social Inequalities, Federal-provincial relations, a "Quebec" section, Femininity and masculinity, and Big Five — [CES 2021 codebook](https://doi.org/10.7910/DVN/XBZHKC)
- The 2025 table of contents adds Tariffs, Ties with US/China/India/Israel, SDO, "How much should be done for Quebec", "Quebec: French Language & Culture Threat", "Quebec Separation", Modern Racism, "Statement: Protect Women", and a full set of CSES Module 6 blocks. These cover media usage, internal efficacy, trust and support for democracy, "Country Better Run & How Democratic", "Trust In", the state of the economy, closeness to a party, "Percent of Women in Parliament & Better Suited to Lead", and "Treatment of Groups" — [CES 2025 codebook](https://doi.org/10.7910/DVN/2YAQ8D)

### Inferences
- For Track A Quebec-francophone distributions, each CES file supports a filter of province = Quebec AND UserLanguage = FR-CA, or mother tongue French. With roughly 23% of ~20k respondents in Quebec and an 80% French target there, a CES file should yield several thousand Quebec francophones (2021 and 2025). That comfortably exceeds WVS.
- CC BY-NC 4.0 allows publishing derived per-option weighted percentages with attribution for non-commercial purposes. A commercial use of canvals would need permission from C-Dem. This reading of CC BY-NC is mine, not a statement from C-Dem.
- CES online samples are opt-in panels (Leger, Qualtrics), not probability samples. That should be disclosed when comparing them with WVS or ISSP.

### Gaps
- The 2015 CES sample sizes per wave and its Quebec sampling design were not extracted. The 2015 Technical Documentation PDF is on Borealis but was not read.
- I did not verify that every 2025 PES item reuses the 2021 wording exactly. The variable stems match (pes25_famvalues, pes25_newerlife, pes25_equalrights, pes25_abort2, pes25_stdofliving, pes25_trust, pes25_womenhome, cps25_quebec_sov, cps25_rel_imp), but item text was only checked for 2021.
- CES 2025 contains CSES Module 6 blocks, but the CSES election-studies table did not yet list a Canadian Module 6 study (see section 4).

---

## 2. C-Dem Democracy Checkup, Provincial/Territorial Election Studies (incl. Quebec), CPEP, CDMRN, Quebec-specific election studies

### Takeaway
C-Dem publishes annual Democracy Checkups (2019–2025) and provincial election studies, including a 2022 Quebec Election Study with a full EN/FR codebook and Quebec-specific identity items. All are free, CC BY-NC 4.0 public microdata. The Democracy Checkup splits its Quebec quota by language, which makes it a clean Quebec-francophone source between elections. CPEP (2011–2014) is also open. I found no downloadable microdata from the Canadian Digital Media Research Network.

### Cited Findings
- **Democracy Checkup DOIs**: 2019 (Dataverse doi:10.7910/DVN/GZOEZZ), 2020 (doi:10.7910/DVN/BVZ2NL), 2021 (doi:10.7910/DVN/KCIK9D), 2022 (doi:10.7910/DVN/21L3YU), 2023 (doi:10.7910/DVN/DACEAE), each also on Odesi — [C-Dem Datasets](https://c-dem.ca/datasets/)
- Democracy Checkup 2024 (Borealis doi:10.5683/SP3/C9U6LH, released 2026-06-26) and 2025 (Borealis doi:10.5683/SP4/UZFAG3, released 2026-10-27) are also public. Both are CC BY-NC 4.0 with codebooks and data in .tab, SPSS and Stata (verified via Dataverse API) — [Borealis DC 2024](https://doi.org/10.5683/SP3/C9U6LH); [Borealis DC 2025](https://doi.org/10.5683/SP4/UZFAG3)
- Democracy Checkup surveys "capture general public opinion about democratic values, public policies, and current issues" when election campaigns are not activating interest — [Dataverse DC 2021](https://doi.org/10.7910/DVN/KCIK9D)
- DC 2023 design: an online sample of 8,027 from the Leger Opinion Panel in May 2023. Quotas were set for age, gender and province from the 2021 Census, and "The quota for Quebec was divided into English language and French language components". The quota table shows Quebec (English) 2.13% (170) and Quebec (French) 20.95% (1,676) of 8,000. Respondents could answer in English or French, and `UserLanguage` records EN or FR-CA — [DC 2023 Codebook](https://doi.org/10.7910/DVN/DACEAE)
- DC 2023 values items by variable name: dc23_pos_family_val, dc23_newerlife, dc23_pos_women_home, dc23_pos_bilingualis, dc23_pos_relig_sym (religious symbols), dc23_civilrights, dc23_pos_govt_jobs, dc23_pos_govt_care, dc23_imm_level, dc23_refugee_level, dc23_inequality_gap, dc23_ties_us, dc23_ties_china, dc23_religion, dc23_religion_import, dc23_womenparl — [DC 2023 Codebook](https://doi.org/10.7910/DVN/DACEAE)
- **Provincial and Territorial Election Studies (C-Dem)**: 2020 Saskatchewan, New Brunswick and BC; 2021 Nova Scotia and Newfoundland and Labrador; 2022 Ontario; 2022 Quebec (Dataverse doi:10.7910/DVN/PAQBDR; Odesi doi:10.5683/SP3/CJQF0U); 2023 Alberta; 2023 Manitoba — [C-Dem Datasets](https://c-dem.ca/datasets/)
- **2022 Quebec Election Study**: "based upon questions asked in the Canadian Election Study, but tailored for the Quebec context". CC BY-NC 4.0, data and codebook unrestricted (verified via Dataverse API) — [Dataverse QES 2022](https://doi.org/10.7910/DVN/PAQBDR)
- QES 2022 design: citation Mahéo, Bélanger, Stephenson and Harell (2023). The study was "available in English and French" and recruited by Leger Opinion. The CPS ran Sep 19/20–23, 2022 with 1,536 completes (1,521 valid); the PES ran Oct 4–15, 2022 with 1,220 kept, an 80% recontact rate. Weights are raked to the 2021 Census and include language — [QES 2022 Codebook](https://doi.org/10.7910/DVN/PAQBDR)
- QES 2022 Quebec-specific items: cps_qc_attach / cps_can_attach (attachment to Quebec and to Canada), cps_langQC ("is the French language threatened…"), cps_qc_pol_independ, cps_qc_referendum, cps_qc_independent, cps_religion, cps_religimp, pes_womenhome, pes_newlifestyles, pes_familyvalues, pes_equalrights, pes_immfitin, pes_immjobs. It also has Quebec-framed parallels (pes_familyvalues_qc "This province would have many fewer problems…", pes_immjobs_qc "Immigrants take jobs away from other Quebeckers" / "…aux autres Québécois") and pes_immecon — [QES 2022 Codebook](https://doi.org/10.7910/DVN/PAQBDR)
- An academic article by Bélanger, Mongrain, Gareau-Paquette and Mahéo uses 2022 QES individual-level data — [CJPS 2024 article](https://www.cambridge.org/core/product/8EB77CFC3379440C8B8EA2191F35F8E3/core-reader)
- **Comparative Provincial Election Project (CPEP) 2011–2014**: Borealis doi:10.5683/SP3/WEFRK8, by Jared Wesley, Loleen Berdahl and others, distributed by CORA. Terms state CC BY-NC 4.0, and public data files are posted as .csv, .sav and .dat with a 2014 codebook — [Borealis CPEP](https://doi.org/10.5683/SP3/WEFRK8)
- **Canadian Digital Media Research Network / Media Ecosystem Observatory**: the 2023 report was available to network members and "upon request" to the wider research community. A 2026 MEO brief uses "a nationally representative survey of 1,518 Canadians". I found no public microdata download — [MEO](https://mediatechdemocracy.com/en/meo/); [MEO 2026 brief](https://mediatechdemocracy.com/files/publications/news-canadians-actually-see_2026.pdf)

### Inferences
- The Democracy Checkups (2019–2025) give a near-annual time series of the same family-values, newer-lifestyles and women-at-home items with an explicit Quebec-French quota cell (about 1,676 in 2023). That is ideal for checking whether Quebec-francophone distributions are stable across years before using them as a benchmark.
- QES 2022 items such as "French language threatened" and attachment to Quebec versus Canada are Quebec-only, with no US analogue. They suit Track A but not Track B.
- CPEP is pre-2015 and provincial. It is useful mainly for trends or provincial comparisons.

### Gaps
- I did not determine whether CPEP covered Quebec's 2012 or 2014 elections, or whether it had French questionnaires.
- I found no other Quebec-only academic election study deposit (e.g., an earlier Bélanger-led 2018 study). Searches surfaced only the C-Dem 2022 QES.
- CDMRN/MEO survey microdata may be obtainable by request, but no public terms were found.

---

## 3. Cross-national programs: ISSP, EVS, earlier WVS waves, LAPOP microdata, Pew, Gallup World Poll, OECD Trust Survey, Global Barometer, Ipsos/Edelman

### Takeaway
- **ISSP**: Canada took part in 1992–2012 and rejoined from 2023 (2023 National Identity and Citizenship; 2025 reports on Work Orientations and Digital Societies). It uses online panels in English and French, and data come free through GESIS after registration.
- **LAPOP**: Canadian microdata from 2006 to 2023 are downloadable for free, with English and French questionnaires and a US online counterpart.
- **Pew**: the 2024 Global Attitudes survey has a Canadian telephone sample in English and French (N=1,163), downloadable with a free account.
- **Gallup World Poll**: licensed, with no practical free path. **OECD Trust Survey**: Canadian microdata on request, non-profit use only.
- **EVS**: I found no Quebec or Canada component.
- **Earlier WVS waves**: Canada has 1982, 1990, 2000 and 2006 waves (Nevitte), with immigrant boosts rather than Quebec boosts.

### Cited Findings
**ISSP**
- "Canada has participated annually in the ISSP between 1992-2012 and between 2023-2028." "All ISSP data can be accessed free of charge via the GESIS". Canadian data enter the international file about 2–3 years after fieldwork. A Canada-only "open access Canadian data file" can be requested by email from PI Sarah Wilkins-Laflamme — [ISSP Canada (Waterloo SCSRU)](https://uwaterloo.ca/statistical-consulting-survey-research-unit/about/projects/issp-canada)
- In the ISSP National Identity series (1995/2003/2013), GESIS lists Canada for 1995 and 2003 but not 2013 — [GESIS ISSP National Identity](https://www.gesis.org/en/issp/data-and-documentation/national-identity)
- ISSP Canada 2023 (National Identity and Citizenship): fielded online Nov 24 – Dec 1, 2023, "in English and French", using the EKOS/Probit panel, which was recruited by RDD. The final N was 2,127 from 42,874 invitations. The sample was stratified by age, gender, 5 regions (including Quebec) and place of birth, with an oversample of the foreign-born. The French translation drew on earlier ISSP French translations and those of the French and Swiss teams. Data were weighted on six socio-demographics. A French-language results report also exists — [ISSP Canada 2023 report (EN)](https://dspacemainprd01.lib.uwaterloo.ca/server/api/core/bitstreams/e1da725d-6c55-43aa-98ae-bcaa63288903/content); [Rapport FR](https://dspacemainprd01.lib.uwaterloo.ca/server/api/core/bitstreams/37643bbb-1d1b-4680-a1c5-7c1edb64b9a1/content)
- The 2023 Canada report is licensed CC BY-NC-ND 2.5 Canada — [UWSpace record](https://uwspace.uwaterloo.ca/items/d310001e-edbc-4940-8d13-ddcf21369b68)
- Later ISSP Canada reports exist: "Work Orientations 2025 – Canada Results Report" and "Digital Societies 2025 – Canada Results Report" — [UWSpace Work Orientations 2025](https://uwspace.uwaterloo.ca/items/c02b6609-e22b-426b-ab65-979b0abf47f2); [UWSpace Digital Societies 2025](https://uwspace.uwaterloo.ca/items/b3a4246f-f34c-4463-b6d5-3ef38a95c598)
- GESIS downloads require a free login. ISSP data are released for "academic research and teaching" (access category A), and GESIS says commercial use is not permitted for most data — [GESIS terms news](https://www.gesis.org/en/gesis-news/article/gesis-has-new-access-categories-and-terms-of-use-for-research-data); [ISSP Data Archive](https://issp.org/data-download/archive/)

**WVS earlier waves (Canada)**
- Canadian WVS waves were fielded in 1981, 1990–91, 1995–97, 1999–2001 and 2005–06. The core sample was boosted with recent immigrants in 2000 and 2006; the 2006 supplement covered Vancouver (151), Toronto (157) and Montreal (192). The 2006 wave used in-person interviews with randomly selected households. Neil Nevitte was the Canadian PI — [IRCC: WVS (Canada) immigrant and native-born comparisons](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/reports-statistics/research/world-values-survey-canada-immigrant-native-born-respondent-comparisons.html)
- The World Database of Happiness has a "CA Quebec 1982" entry aggregating Quebec respondents across waves 1, 2, 4 and 5 (N=1,038) from a merged WVS/EVS file. The two sources disagree on wave dates (1981 vs 1982, 2005 vs 2006) — [WDH Quebec entry](https://worlddatabaseofhappiness.eur.nl/studies/World%20Values%20Survey%20(2004):%20study%20CA%20Quebec%201982-6954)
- WVS-8 was "planned for 2024-2026" — [IHSN WVS Canada 2020 study description](https://catalog.ihsn.org/catalog/11559/study-description)
- WVS download license: free for non-profit use, provided citations are sent to the WVS Association and "the data files themselves are not redistributed" — [WVS download license page](https://www.worldvaluessurvey.org/AJDownloadLicense.jsp)

**LAPOP AmericasBarometer microdata (Canada and US)**
- Canada 2023: N=2,500, weighted, fieldwork July 20 – Aug 4, 2023 by the Environics Institute for LAPOP. The questionnaire was "programmed in English and French". Respondents came from opt-in panelists matched on region, gender and age, then weighted by region, age, gender, education and language. Strata were Western 1,000, Central 1,200 and Atlantic 300. "As in previous round… we conducted online surveys in the U.S." "All country datasets and reports available for download for free at" LapopSurveys.org. The weight variables are `wt` (country) and `weight1500` (pooled) — [ABCAN2023 Technical Report](https://www.vanderbilt.edu/lapop/canada/ABCAN2023-Technical-Report-v4.0-FINAL-eng-231117.pdf)
- French Canadian questionnaires are posted for 2023, 2021, 2018/19, 2014 and 2010 — [ABCan2023 FR questionnaire](https://www.vanderbilt.edu/lapop/canada/ABCan2023-Canada-Questionnaire-v9.3.5.0-Fra-230816-W.pdf); [ABCan2021 FR](https://www.vanderbilt.edu/lapop/canada/ABCan2021-Canada-Questionnaire-v17.5.4.5-Fra-210702-W.pdf); [ABCan18 FR](https://www.vanderbilt.edu/lapop/canada/ABCan18_V12.0.9.1-French-190627_W.pdf); [can 2014 FR](https://lapop.app.vanderbilt.edu/datasets/resources/single/can_2014_qd_fra_p_v15-2.pdf)
- A Canada 2006–2019 time-series dataset exists (DOI 10.15695/lapop/AEDA2190) — [LAPOP can_ts](https://lapop.app.vanderbilt.edu/datasets/download/can_ts)
- Access: the core country datasets are free. A paid subscription adds merged multi-country and multi-year files plus support. Users may not redistribute the data — [LAPOP data access](https://www.vanderbilt.edu/lapop/data-access.php); [LAPOP free access](https://www.vanderbilt.edu/lapop/free-access.php)

**Pew Research Center**
- Canada, Spring 2024 Global Attitudes: dual-frame RDD telephone (41% landline, stratified by province plus the Montreal, Toronto and Vancouver CMAs; 59% mobile). Languages English and French; fieldwork Jan 25 – Apr 21, 2024; N=1,163; margin of error 3.4 — [Pew Spring 2024 methodology PDF](https://pewresearch.org/wp-content/uploads/sites/20/2024/06/SR_24.06.03_views-of-eu_methodology.pdf)
- The Spring 2024 dataset covers 35 countries (citation doi:10.58094/dwf6-w702) and requires a free Pew account plus agreement to Pew's dataset Terms of Use. An erratum dated Aug 14, 2026 concerns the Mexico translation — [Pew Spring 2024 Survey Data](https://www.pewresearch.org/dataset/spring-2024-survey-data/)
- Pew also hosts international religion survey datasets — [Pew international religion survey data](https://www.pewresearch.org/religion-datasets/international-religion-survey-data/)

**Gallup World Poll**
- Access is mainly through institutional library licenses with mediated or extract access (Harvard, UVA, Penn, Cornell, WashU). An AWS Marketplace listing shows a 12-month commercial license at $35,000. American University reports losing access as of Nov 10, 2025 — [Harvard library guide](https://guides.library.harvard.edu/public_opinion/gallupmicro); [AWS Marketplace listing](https://aws.amazon.com/marketplace/pp/prodview-uapupqnfizgci); [American University guide](https://subjectguides.library.american.edu/az/gallup-poll-microdata)

**OECD Trust Survey**
- Canada took part in the 2023 round (30 OECD countries, Oct–Nov 2023), and a 2025/2026 round has a Canada country note. The Public Use Microdata is available on request by submitting Terms of Use to govtrustinfo@oecd.org. Conditions are non-profit use only, no re-identification, and sharing published results with the OECD — [OECD Trust Survey data](https://oecd.org/en/data/datasets/oecd-trust-survey-data.html); [Terms of use](https://oecd.org/en/topics/sub-issues/trust-in-government/terms-of-use-for-oecd-trust-survey-public-use-microdata.html); [Canada 2024 note](https://www.oecd.org/en/publications/oecd-survey-on-drivers-of-trust-in-public-institutions-2024-results-country-notes_a8004759-en/canada_1d3c42d0-en.html); [Canada 2026 note](https://www.oecd.org/en/publications/2026/06/oecd-survey-on-drivers-of-trust-in-public-institutions-2026-results-country-notes_6dae3a76/canada_f3eaf3e1.html)

### Inferences
- ISSP is the strongest probability-ish, values-module cross-national source for Canada after 2023. The 2023 national-identity module, with immigration and national-pride batteries, can be paired with the US ISSP 2023 file, which is typically fielded through the GSS (not verified here). The data cannot be redistributed, but derived percentages are generally publishable under GESIS academic-use terms. Confirm the current "scientific use" wording first.
- LAPOP Canada microdata (2010–2023) add French verbatims plus an identically worded US online survey in the same round. That gives a Track B Canada–US gap source beyond the project's existing 2019 and 2025 reports. Each Canada round is only about 1,500–2,500 respondents, so Quebec-francophone subsets will be small (a few hundred).
- Pew Canada (about 1,000–1,200, telephone) has French fieldwork but no visible Quebec booster. Its strength is identically worded Canada–US items on religion and global attitudes.
- Gallup World Poll is impractical for an open benchmark: it is licensed and redistribution is restricted.
- The OECD Trust Survey covers institutional trust only, not broad values.

### Gaps
- **EVS**: I found no source showing a Quebec or Canadian EVS component. The only link is that the WVS/EVS trend files merge Canadian WVS data. EVS should be treated as having no Canadian sample unless verified.
- I did not obtain the exact ISSP module-by-year list for Canada's 1992–2012 participation. The GESIS Religion page returned HTTP 403, so Canadian participation in Role of Government (1996, 2006), Social Inequality (1992, 1999, 2009) and Religion (1998, 2008) is unconfirmed.
- I did not confirm whether Pew Canada samples were included in its 2002–2007 Global Attitudes rounds, or the US comparison sample mode (ATP) for 2024.
- Global Barometer, Ipsos and Edelman: I did not research these in depth. I found no evidence of public microdata with Canadian samples. Edelman and Ipsos publish reports, not microdata, as far as I know (not verified here).
- I found no source confirming Canadian WVS-8 fieldwork.

---

## 4. Canada–US parallel academic surveys and CES ↔ ANES item matching (Track B)

### Takeaway
Two routes give genuinely identical wording across the two countries:
- **CSES**: the module questions sit inside both the CES and the ANES. The modules where both countries are released are 1 (CA 1997, US 1996), 2 (2004 for both), 3 (2008 for both), 4 (CA 2011 and 2015, US 2012) and 5 (CA 2019, US 2016 and 2020). Module 6 has US 2024 released and Canadian items embedded in CES 2025.
- **Shared CES/ANES Likert items**: the clearest pair is "traditional family values", which appears in ANES 2024 and in CES 2019, 2021 and 2025. The CES also carries the classic ANES moral-traditionalism and egalitarianism items "newer lifestyles…" and "gone too far in pushing equal rights…". I did not find either of those two in the ANES 2024 file.

Nevitte's North American values-convergence work rests on WVS 1981/1990 data.

### Cited Findings
- CSES election studies table: **Canada** M1 1997, M2 2004, M3 2008, M4 2011 and 2015, M5 2019, M6 none listed yet. **United States** M1 1996, M2 2004, M3 2008, M4 2012, M5 2016 and 2020, M6 2024 — [CSES Election Studies](https://cses.org/data-download/download-data-documentation/election-studies/)
- The CSES Module 6 collaborators page lists the Canadian team (Stephenson, Harell, Rubenson, Loewen) and the US team, and Module 6 ("Representative Democracy Under Pressure", 2021–2026) is still in advance release — [CSES Module 6](https://cses.org/data-download/cses-module-6-2021-2026/)
- CES 2025 includes CSES Module 6 blocks (media usage, efficacy, trust and support for democracy, women in parliament and "better suited to lead", treatment of groups, and more). CES 2019 included CSES Module 5 in both modes' post-election waves — [CES 2025 codebook](https://doi.org/10.7910/DVN/2YAQ8D); [Stephenson et al. 2020](https://www.cambridge.org/core/journals/canadian-journal-of-political-science-revue-canadienne-de-science-politique/article/measuring-preferences-and-behaviours-in-the-2019-canadian-election-study/540E739DF7F62AD882A5812DD0E0BF2D)
- ANES 2024 Time Series post-election variables include V242259 "Fewer problems if there was more emphasis on traditional family values" and V242258 "The world is changing & we should adjust view of moral behavior". The egalitarianism items are V242254 "Society should make sure everyone has equal opportunity", V242255 "We'd be better off if worried less about equality", V242256 "Not a big problem if some have more chance in life" and V242257 "If people were treated more fairly we would have fewer problems". Immigration items include V242227 "What should immigration levels be", V242228 "How likely immigration will take away jobs", V242235 (immigrants good or bad for the economy) and V242236 (importance of adapting to US customs) — [ANES 2024 SDA codebook](https://sda.berkeley.edu/sdaweb/docs/anes2024full/DOC/hcbkx02.htm)
- The ANES Guide lists the "traditional family ties" item as a series running from 1986 to 2024 — [ANES Guide](https://electionstudies.org/resources/anes-guide/)
- ANES 2024 codebook headings also include "Guaranteed Job-Income 7 Point Scale", "Abortion 7 Point Scale", "Preferred Roles for Men and Women", "Religion and Religious Beliefs" and "Trust in Government and People" — [ANES 2024 SDA index](https://sda.berkeley.edu/sdaweb/docs/anes2024full/DOC/hcbkh01.htm)
- ANES data downloads are free but require agreeing to terms of use: use for research and statistical purposes, no investigation of individual respondents, and citation of ANES. Restricted data go through the ICPSR Virtual Data Enclave — [ANES Data Center](https://electionstudies.org/data-center/); [ANES 2013 announcement](https://electionstudies.org/anes-announcement-june-2013)
- Nevitte's *The North American Trajectory* (1996) argues that economic integration is reinforced by "increasingly similar cultural values" across the US, Canada and Mexico. A Basáñez, Inglehart and Nevitte paper revisits this using WVS 1980 and 1990 data — [Routledge](https://www.routledge.com/The-North-American-Trajectory-Cultural-Economic-and-Political-Ties-among-the-United-States-Canada-and-Mexico/Nevitte/p/book/9780202305578); [core.ac.uk paper](https://core.ac.uk/download/286780528.pdf)

**CES ↔ ANES matching table (wording verified on the CES side from the 2021 codebook; on the ANES side from the 2024 variable labels only)**

| CES item (2021/2025) | ANES 2024 counterpart | Match quality |
|---|---|---|
| pes21_famvalues "This country would have many fewer problems if there was more emphasis on traditional family values." | V242259 "Fewer problems if there was more emphasis on traditional family values" (label) | Near-identical stem; ANES scale not verified |
| pes21_newerlife "Newer lifestyles are contributing to the breakdown of our society." | None found in 2024 labels (closest: V242258 moral behavior) | Classic ANES moral traditionalism wording, but not in ANES 2024 as far as found |
| pes21_equalrights "We have gone too far in pushing equal rights in this country." | ANES 2024 egalitarianism set V242254–V242257 does not include it | Classic ANES egalitarianism wording; not found in 2024 |
| pes21_stdofliving (govt ensure decent standard of living vs leave people to get ahead) | Guaranteed Job-Income 7-point scale | Conceptual match only; different format |
| cps21 immigration more/fewer/same | V242227 immigration levels | Conceptual; response scales differ (ANES is a 5-point increase/decrease, not verified here) |
| pes21_immigjobs "Immigrants take jobs away…" (Likert) | V242228 "How likely immigration will take away jobs" | Conceptual; different format |
| pes21_trust "most people can be trusted…" | ANES "Trust in Government and People" section | Likely the same classic item; ANES variable not confirmed |
| pes21_abort2 (banned yes/some/no) | Abortion 7-point / 4-category | Different format |
| CSES M5 (CES 2019) / M6 (CES 2025) | CSES M5 (ANES 2020) / M6 (ANES 2024) | Identical by CSES design |

### Inferences
- For Track B, the cleanest Canada–US gaps with identical items are:
  - CSES module items, either from the harmonized CSES integrated files or extracted from the CES and ANES files directly.
  - "Traditional family values", using CES 2021 or 2025 against ANES 2024.
  - WVS and LAPOP, which are already designed cross-nationally.
- The CES clearly borrowed the ANES moral-traditionalism and egalitarianism wordings. But "newer lifestyles" and "equal rights gone too far" may need an older ANES wave, or the ANES Cumulative Data File, for the US side. That would create a year mismatch.
- The CES and ANES differ in mode: the CES is an online opt-in panel, while the ANES 2024 combines address-based sampling across web, phone, video and paper. Track B gaps should be computed within-study only where possible (CSES, WVS, LAPOP, Pew, ISSP).

### Gaps
- I could not access the full ANES 2024 questionnaire text (electionstudies.org returned 403), so the ANES response scales and exact wording are unverified beyond the SDA variable labels.
- I did not check the ANES Cumulative Data File variable IDs for "newer lifestyles" and "equal rights gone too far", or the last year each was asked.
- I did not check whether the CSES has already integrated Canada 2021 or 2025 into Module 6 advance releases beyond the table, which lists none.
- Pew 2002–2007 Canada–US comparisons and Adams-style Environics social-values data (proprietary) were not verified as available microdata.

---

## 5. WVS Canada 2020 microdata: can Quebec francophone distributions be computed?

### Takeaway
Yes. The Canada WVS-7 country file (v5.0, 4,018 cases, 384 variables) contains province (N_REGION_ISO, with Quebec n=1,003, 25% of cases), interview language (S_INTLANGUAGE: French n=927), language at home (Q272: French n=962), and weights (W_WEIGHT, S018, PWGHT). Quebec × French distributions can be computed directly from the existing project file. The fieldwork mode is reported inconsistently across sources.

### Cited Findings
- The Canada WVS-7 file (WVS_Wave_7_Canada_Stata_v5.0) has 384 variables and 4,018 cases. Its variables include N_REGION_ISO "Region ISO 3166-2", N_REGION_WVS "Region country specific", S_INTLANGUAGE "Language in which interview was conducted", LNGE_ISO, W_WEIGHT "Weight", S018 "Equilibration weight-1000", PWGHT "Population size weight", and Q263–Q268 (immigrant status and country of birth) — [IHSN WVS Canada 2020 data dictionary](https://catalog.ihsn.org/catalog/11559/data-dictionary/F1)
- N_REGION_ISO unweighted counts: CA-QC Quebec 1,003 (25%), CA-ON 1,004 (25%), CA-BC 752 (18.7%), CA-AB 377, CA-MB 223, CA-NS 170, CA-NB 165, CA-SK 152, CA-NL 128, CA-PE 44. No territories appear — [IHSN N_REGION_ISO](https://catalog.ihsn.org/catalog/11559/variable/F1/V14?name=N_REGION_ISO)
- S_INTLANGUAGE: English 3,091 (76.9%), French 927 (23.1%) — [IHSN S_INTLANGUAGE](https://catalog.ihsn.org/catalog/11559/variable/F1/V20?name=S_INTLANGUAGE)
- Q272 language at home: English 2,815 (70.1%), French 962 (23.9%), others small — [IHSN Q272](https://catalog.ihsn.org/catalog/11559/variable/F1/V304?name=Q272)
- Data collection was credited to Léger, with Guy Lachapelle (Concordia, CEVAS) as Canadian PI — [Waterloo "Canadian Religion in Global Perspective"](https://uwspace.uwaterloo.ca/handle/10012/17849); [GHDx record](https://ghdx.healthdata.org/node/533699)
- The mode conflicts across sources. The World Database of Happiness lists "probability multi-stage cluster" with CAPI for CA 2020, but its separate "CA 2021" entry (also N=4,018) describes a stratified area sample with CAPI and paper — [WDH CA 2020](https://worlddatabaseofhappiness.eur.nl/studies/europeanworld-values-survey-2021-study-ca-2020-19693); [WDH CA 2021](https://worlddatabaseofhappiness.eur.nl/studies/World%20Values%20Survey%20(2022):%20study%20CA%202021-20374)

### Inferences
- With about 1,003 Quebec cases and about 927 French interviews, the Quebec × French-interview cell is probably about 850–900 respondents. That figure is my estimate, since cross-tabs were not run. It is large enough for per-option distributions on most WVS items, with margins of about ±3–4 points.
- Quebec is about 25% of the unweighted sample, close to its population share of roughly 22–23%. So no large Quebec oversample is evident, but W_WEIGHT should still be applied.
- The WVS license bars redistributing the data files themselves but not derived statistics with citation. Publishing Quebec-francophone percentages derived from the file appears compatible with that.

### Gaps
- The official WVS-7 Canada methodology report was not retrieved, so the actual mode remains unresolved. Léger usually runs online panels; WDH says CAPI.
- The N_REGION_WVS coding (e.g., Montreal versus the rest of Quebec) was not inspected.

---

## 6. Consolidated inventory (summary of the above, for the report writer)

### Takeaway
Ranked for canvals:
1. CES 2019, 2021 and 2025, plus Democracy Checkups 2019–2025 (Track A; EN/FR verbatims; large Quebec-French samples; CC BY-NC).
2. WVS-7 Canada Quebec subsample (already held).
3. ISSP Canada 2023+ (EN/FR; free through GESIS; US counterpart in ISSP).
4. LAPOP Canada microdata 2010–2023 (EN/FR; free; identical US online survey; Track B).
5. CSES modules inside the CES and ANES (Track B identical wording).
6. 2022 Quebec Election Study (Quebec-only, EN/FR).
7. Pew Global Attitudes Canada (EN/FR telephone; free account; Track B).

Lower priority: CPEP 2011–14, OECD Trust Survey (on request), Gallup World Poll (licensed, costly), CDMRN (no public microdata), EVS (no Canada found).

### Cited Findings
| Program | Years (Canada) | Canadian sample / mode | French Q? | Quebec/francophone ID | US counterpart | Access & license | URL |
|---|---|---|---|---|---|---|---|
| CES | 2015, 2019, 2021, 2025 | 2015 phone + mailback + web (4 waves); 2019 online 37,822 + phone 4,021; 2021 online 20,968 / 15,069; 2025 online 20,180 / 14,075 (Leger) | Yes (FR docs, FR-CA UserLanguage) | 80% FR quota in QC; province; UserLanguage; mother tongue | ANES (shared items); CSES M5/M6 | Free, Dataverse/Borealis, CC BY-NC 4.0 | [2021](https://doi.org/10.7910/DVN/XBZHKC), [2025](https://doi.org/10.7910/DVN/2YAQ8D), [2015](https://doi.org/10.5683/SP3/MT9Q6M), [2019](https://doi.org/10.7910/DVN/DUS88V) |
| Democracy Checkup | 2019–2025 annual | 2023: 8,027 online (Leger) | Yes | QC quota split EN/FR (1,676 QC-FR in 2023) | None direct | Free, CC BY-NC 4.0 | [C-Dem](https://c-dem.ca/datasets/), [DC 2025](https://doi.org/10.5683/SP4/UZFAG3) |
| Quebec Election Study 2022 | 2022 | 1,536 / 1,220 online (Leger) | Yes | Quebec-only; UserLanguage | None | Free, CC BY-NC 4.0 | [QES](https://doi.org/10.7910/DVN/PAQBDR) |
| C-Dem PTES | 2020–2023 (SK, NB, BC, NS, NL, ON, QC, AB, MB) | Online | Not verified for all | Province-specific | None | Free (Dataverse/Odesi) | [C-Dem](https://c-dem.ca/datasets/) |
| CPEP | 2011–2014 | Not extracted | Not verified | Not verified | None | Free, CC BY-NC 4.0 | [Borealis](https://doi.org/10.5683/SP3/WEFRK8) |
| WVS Canada | 1982, 1990, 2000, 2006, 2020 | 2020: 4,018 (Léger; mode disputed) | Yes (927 FR interviews) | N_REGION_ISO QC=1,003; S_INTLANGUAGE | WVS US 2017 | Free, non-profit, no redistribution of files | [IHSN](https://catalog.ihsn.org/catalog/11559) |
| ISSP Canada | 1992–2012; 2023–2028 | 2023: 2,127 online EKOS/Probit (RDD-recruited panel) | Yes | Region stratum incl. Quebec | US ISSP (GSS, not verified) | Free with GESIS registration; academic use | [Waterloo](https://uwaterloo.ca/statistical-consulting-survey-research-unit/about/projects/issp-canada) |
| LAPOP AmericasBarometer (microdata) | 2006–2023 | 2023: 2,500 online matched opt-in (Environics) | Yes (2010, 2014, 2018/19, 2021, 2023 FR Qs) | Weighted by language; region strata | US online, same round | Free core files; no redistribution | [LAPOP](https://www.vanderbilt.edu/lapop/data-access.php) |
| CSES | CA 1997, 2004, 2008, 2011, 2015, 2019 (+2025 items in CES) | Via CES | Via CES | Via CES | US 1996–2024 | Not verified (cses.org) | [CSES](https://cses.org/data-download/download-data-documentation/election-studies/) |
| Pew Global Attitudes | 2024 (others not verified) | 1,163 telephone RDD | Yes | Province/CMA strata | US in same survey | Free account; Pew ToU | [Pew](https://www.pewresearch.org/dataset/spring-2024-survey-data/) |
| OECD Trust Survey | 2021?, 2023, 2025 | Not extracted | Not verified | Not verified | Not verified | Microdata on request; non-profit | [OECD](https://oecd.org/en/data/datasets/oecd-trust-survey-data.html) |
| Gallup World Poll | Annual | Not extracted | Not verified | Not verified | Yes | Licensed (e.g., $35k/yr commercial listing) | [Harvard guide](https://guides.library.harvard.edu/public_opinion/gallupmicro) |
| EVS | None found | — | — | — | — | — | (no source) |

### Inferences
- The CES and Democracy Checkup families alone can supply dozens of fixed-response values items with official French verbatims and Quebec-French subsamples in the thousands. They should be the backbone of Track A beyond the WVS.
- For Track B, within-program Canada–US pairs (WVS, LAPOP, ISSP, Pew, CSES) avoid cross-study mode confounds. CES↔ANES pairs add more items but mix opt-in online samples (CES) with the ANES multi-mode design.

### Gaps
- Whether Canada took part in the 2021 OECD Trust Survey round, and the US participation status.
- Global Barometer, Ipsos and Edelman microdata were not researched in depth.
- The sample sizes and Quebec handling for the C-Dem provincial studies other than Quebec, and for CPEP, were not extracted.
