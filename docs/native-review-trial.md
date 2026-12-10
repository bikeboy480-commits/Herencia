# Native Mexican Spanish reviewer | HQ-07 trial brief v0.1

2026-12-09. Spoiler-free, noncanonical C-6 source.

**STATUS: optional / deferred.** Matt's 2026-12-10 decision (engine #9 comment 7595694647) removes external native-language review as a production, merge, slice-acceptance or release gate. Do not recruit, contact, hire or pay reviewers. This document is retained as a historical trial reference for optional future feedback only. Current acceptance is CM internal linguistic/semantic review, Dialogue revision, TD strict validation, actual matcher/route tests and playtest. Prior statements below about mandatory review or next outreach decisions are superseded; no native_verified claim without actual review.

Historical brief: Prepared under HQ authorization (engine issue #9 comment 7560973731). No hiring, payment, outreach or native verification has occurred; this is the material for a proposed paid trial after Matt approves terms. External native review is no longer required before production lock or any other gate.

## 1. Role and sourcing

Seek a native Mexican Spanish speaker with current familiarity with everyday Mexican speech, ideally central Veracruz / Xalapa register (regional basis is provisional), experience teaching Spanish as an additional language to beginners or editing conversational dialogue, and ability to explain variants without treating regional usage as error. Familiarity with English helpful for scaffold review; regional expertise and teaching expertise may be separate reviewers. No assumption that institutional affiliation alone establishes native status.

Verified public sourcing channels (checked 2026-12-09):
- First choice: Universidad Veracruzana, Escuela para Estudiantes Extranjeros (Xalapa). The institution offers Spanish teaching and a teacher-training diploma in ELE, and publishes a school contact. https://www.uv.mx/eee/directorio/ and https://www.uv.mx/eee/diplomados/ ; institutional inbox eeeuv@uv.mx. Ask if an independent instructor/alumnus can be referred for a small paid editorial review. Regional fit makes this a strong starting point, not an endorsement or confirmation of availability.
- Backup: UNAM CEPE, Spanish-as-foreign-language teacher education, https://www.cepe.unam.mx/especializaciones/esp and https://cepe.unam.mx/quienes-somos ; public institutional inbox informes@cepe.unam.mx. Ask for independent reviewer referrals with Mexican usage/learner experience. Central Veracruz familiarity to be confirmed separately.

No person selected, contacted, contracted or paid. HQ/Matt approves contact, scope, compensation and privacy terms before anyone is asked to work. Do not give external reviewers private repository access or unreleased story material for this trial. Share only selected Pueblo de Pruebas excerpts or a noncanonical build approved for external sharing. Verify current source version before sending.

## 2. Suggested outreach (unsent, Spanish draft)

Buscamos a una persona hablante nativa de español de México, de preferencia familiarizada con el habla cotidiana de Veracruz, con experiencia en enseñanza de español como lengua adicional o revisión de diálogos. Estamos preparando una prueba breve remunerada para evaluar la naturalidad, el registro y la variedad de respuestas en un videojuego educativo. La prueba usa material de demostración, sin contenido narrativo del juego. ¿Podrían orientarnos hacia alguna persona interesada en este tipo de colaboración independiente? Antes de iniciar, acordaríamos el alcance, la remuneración y el manejo del material. Muchas gracias.

## 3. Trial scope and source

Proposed 30–45 minutes of paid reviewer time, not an agreed rate or commitment. Allow more time by agreement if needed. No gameplay expertise required. Use existing C-6 noncanonical Pueblo de Pruebas v0.4.0 from engine main d06c2fdfc858a814675b283001f0228a62ee8a36, C-6 merged #21. Exact source files:
- content/pueblo_de_pruebas/strings/es-MX.json (blob 1fed97f4ae8410e005247670edd7edf3c02728f7), and corresponding English scaffolds.
- content/pueblo_de_pruebas/lexicon/lexicon.json (blob 438dcaba005f357a17e5bfa7132e96b0b911e1d8).
- content/pueblo_de_pruebas/match_tests/basicos.json (blob 0f157b828fb457af88ac63aab5fda3c09b81f756).
- C-6 closeout issue #9 comment 7445590090; known slot routing and repair limitations. Review the language independently, not a request to approve engine behavior or C-6 anew.

### Exercise A: natural dialogue and register (six samples)

For each string, mark acceptable as is / revise / context-dependent; give a natural variant if useful and explain register or region. Do not rewrite merely for personal preference.

| String suffix (pdp.str.) | Existing Spanish | Context |
|---|---|---|
| tienda_saludo_1 | Buenos días. Pásele. | Shopkeeper to customer |
| tienda_mande | ¿Mande? | Shopkeeper did not understand |
| tienda_pregunta | ¿Qué va a llevar? | Shopkeeper asks order |
| tienda_no_hay | Perdón, ¿qué va a llevar? Tenemos pan. | Repair / availability response |
| vecino_antes | ¿Me trae un pan de la tienda? | Neighbor's request |
| guia_info_acentos | Aquí casi siempre puedes escribir sin acentos. Algunas palabras cambian de significado con el acento. Por ejemplo, «sí» sirve para aceptar y «si» para poner una condición. | Tutorial explanation of game matching; not general spelling advice |

For the first five, indicate whether a newcomer would understand with minimal scaffolding; explain tú/usted, social relationship and possible regional preference. For the last, distinguish normal written Spanish from game input tolerance and comment on clarity for beginners.

### Exercise B: semantic intent variants (five groups)

Review the existing lexicon IDs and all forms in the requested subset; classify forms as same intent, context-dependent, different meaning, or not natural. Offer two common alternative formulations where useful; no quota or forced synonym. Keep negation and referent meaning intact.

| Intent suffix (pdp.int.) | What to examine |
|---|---|
| greet | Hola; Buenos días; Buenas tardes; Buenas; Buenas noches. Time/context and register. |
| ask_price | ¿Cuánto cuesta? / ¿Cuánto es? / ¿Cuánto cuesta {item}? / ¿A cómo está {item}? Explain which contexts make each natural. |
| request_item | Quiero {item}; Quiero {item}, por favor; ¿Me da {item}, por favor?; ¿Me puede dar {item}, por favor? Consider politeness, articles and referent. |
| repeat | ¿Puede repetirlo?; Otra vez, por favor; Más despacio, por favor; No entiendo; ¿Me repite, por favor?; No entendí. Identify differences between noncomprehension, repetition and slower speech, and an appropriate response to each. |
| refuse / affirm | No, gracias; No quiero; Sí; Claro; Está bien. Distinguish refusal, agreement, acknowledgement and conditional si. |

The final row contains two intents, reviewed together to identify contrast. Check naturalness of item expansions (pan/agua), not literal brace placeholders. Treat register and semantic difference as review judgments; the engine's current matching is not language truth.

### Exercise C: repair and false positives

Review basicos.json cases pedido_no_listado, negacion_estricta, repetir_error_tipografico, si_sin_acento, precio_slot and pedido_slot. In each, explain whether the typed utterance is understandable Spanish and whether current intent mapping makes sense; note when the system should clarify or offer alternatives. In particular an unlisted valid item is not wrong Spanish; a typo can be intelligible even if matcher uncertain; an unaccented si may be ambiguous in text; distinct referents must not cause wrong item delivery. Do not suggest accepting reversed negation or unsafe semantic conflation. Assess existing repair line aclarar_repite and recommend a more informative repair approach if appropriate; no implementation requested.

### Exercise D: provenance and English scaffold

Compare matching English strings for three of the A samples against Spanish meaning, tone and beginner accessibility. Mark literal but misleading translation separately from natural adaptation. Provide short reviewer background: native speaker self-attestation, region(s) of upbringing/use, current regional familiarity, relevant teaching/editing experience, date and source revision, permission to retain review notes internally. No sensitive identity documents needed; use an internal reviewer ID in public reports.

## 4. Scoring rubric for selecting reviewer (not a learner assessment)

Six dimensions, each 0 absent/incorrect, 1 partial or unsupported, 2 clear and grounded, 3 thorough and nuanced. Proposed internal selection guidance: at least 12/18 and no zero in semantic accuracy, repair, or provenance; never substitute numerical score for discussion of serious errors. No reviewer paid trial begins without approved terms.

| Dimension | Evidence for 3 |
|---|---|
| Naturalness | recognizes conversational Mexican usage, proposes economical alternatives, avoids prescriptive overcorrection |
| Register | explains speaker relationship, tú/usted, politeness, region and context |
| Semantic variants | differentiates intent from formulation, preserves referents, negation, meaningful contrast |
| Repair and accessibility | gives specific clarification and beginner-friendly alternatives, distinguishes language from matcher limitations |
| Authenticity and bilingual scaffold | preserves Mexican usage, recognizes variation, accurate English meaning, no stereotypes |
| Provenance and reproducibility | clear regional/teaching background, revision and item-linked dispositions, uncertainty explicitly marked |

Output template: reviewer code | source revision | item ID | context | disposition (accept/revise/context-dependent) | proposed wording | intent/register rationale | severity (meaning-critical, naturalness, preference) | uncertain/regional note | English scaffold note. Keep notes private and share counts/categories only. No canonical material in trial.

## 5. Production workflow

Curriculum Manager reviews responses and adjudicates disagreements, consulting a second region-informed reviewer when needed. Implement approved wording only in later authoring work with technical director and actual matcher regression fixtures. If external feedback is later commissioned, an actual native speaker must review the final text/formulations in context before native-verified status; if materially revised, return to draft/review. Record reviewed ID/version, reviewer, date and disposition, not merely candidate credentials. Internal review, native verification, validator pass and learner playtest are separate. C-6 remains completed internal review; actual native verification and hands-on language acceptance remain outstanding. Track effort (items reviewed, meaningful corrections, time with consent, rework) for production benchmarking; no invented rates or release promises. 

## 6. HQ-07 sourcing checkpoint (2026-12-10)

Gate B authorization engine #9 comment 7592878045: source actual prospective native Mexican reviewer(s) using existing trial; no payment/hiring authorization. Public professional leads inspected today, with source links retained. Public profiles are self-reported professional evidence, not an independent verification of native status, availability, willingness to review game material or credentials. The 30–45 minute noncanonical trial and six-dimension rubric above remain unchanged. No sealed content should be shared with prospects.

| Lead | Why relevant | Qualification / next action |
|---|---|---|
| UV Escuela para Estudiantes Extranjeros, Mtra. Celia Cristina Contreras Asturias (ELE diploma coordinator) | Current institutional directory and 2026-2 course notice identify the coordinator and ELE teacher-training program. Public academic program includes communicative competence, language/culture, evaluation and materials design. Strong regional professional referral route. | Ask for referral to an independent native Mexican reviewer familiar with Xalapa/central Veracruz and beginner dialogue editing. Contact only after HQ/Matt authorizes; eeeuv@uv.mx or celcontreras@uv.mx (published institutional contact). Sources https://www.uv.mx/eee/directorio/ and https://www.uv.mx/eee/cursos/courses-2026-2/ and https://www.uv.mx/edu-cont/general/diplomado-didactica-del-espanol-como-lengua-extranjera-2/. Coordinator's native status and availability not established; referral, not assumed hire. |
| Magda (Superprof, Xalapa-Enríquez) | Listing describes native Spanish and a diploma in teaching Spanish to foreigners, online conversation and correction. | Strong individual trial candidate if credential, regional background, English scaffold skill and willingness confirmed. Listing: https://www.superprof.mx/clases/espanol-para-extranjeros/xalapa/ ; individual profile link https://www.superprof.mx/diplomada-ensenanza-del-espanol-para-extranjeros-ofrece-practica-conversacion-con-correcciones-momento.html could not be independently opened, so verify before contacting. No availability or terms established. |
| Alejandra F. (Preply) | Public profile explicitly reports native Mexican Spanish, residence in Xalapa, individualized beginner/conversational teaching, intermediate English. | Credible regional conversational second-reader prospect, not necessarily sole pedagogical reviewer; profile explicitly lacks formal teaching experience. https://preply.com/en/tutor/6450760 . Confirm suitability for editorial work, trial terms, confidentiality and platform rules; cached profile does not establish current availability. |
| Bertha Evelia (Superprof, Xalapa listing) | Profile self-reports native Mexican Spanish and English ability, practical conversational teaching. | Backup for bilingual naturalness/scaffold review; ask about local upbringing, teaching/editorial experience and availability. https://www.superprof.mx/speak-spanish-with-confidence-from-day-one-bertha-from-mexico-spanish-native-language-and-speak-english.html . Listing not proof of actual reviewer qualification. |

Prioritize the UV referral for the lead reviewer, Magda as an individually identifiable alternative subject to confirmation, and Alejandra or Bertha as possible independent regional/conversational reviewers. Jorge L. (Preply, Xalapa) appeared relevant but the opened profile explicitly said not accepting new students; do not rely on that as an available lead. No current rate or slot asserted, no payment arrangement, no contact sent. Obtain agreement on editorial scope, price, confidentiality and lawful sharing, then run the existing noncanonical trial and document the actual result. Do not require free work or misrepresent editorial work as a language lesson; use platform-compliant contact and terms. For first slice review additionally ask about ordinary transit/address language, small-town neighbor register, tool and location terms, respectful requests/decline, contextual rephrase and English scaffold accuracy. Review actual canonical draft items only after appropriate confidentiality and approval; no automatic native-verified status from hiring or credentials alone.

**Current disposition:** deferred unless Matt explicitly requests external feedback later. No outreach, engagement or payment authorized. Internal review and tested behavior govern acceptance; do not claim native verification.
