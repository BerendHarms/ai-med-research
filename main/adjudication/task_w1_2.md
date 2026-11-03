# Adjudication task w1-2 (17 files)

## NCT01505933
- extract: /home/user/ai-med-research/main/extracts/NCT01505933.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01505933.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01505933.json
- disagree J7@0: A = "EFFICACY"; B = "SAFETY"

## NCT01676311
- extract: /home/user/ai-med-research/main/extracts/NCT01676311.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01676311.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01676311.json
- disagree J1.category: A = "BUSINESS_FUNDING"; B = "ENROLLMENT"
- disagree J1.subtype: A = "EXPLICIT_BUSINESS"; B = null
- disagree J2@1: A = ["OG001", ["OG000"], []]; B = "<missing>"
- disagree J3@1: A = "SUPERIORITY"; B = "<missing>"
- disagree J4@0: A = ["LOWER", null]; B = ["HIGHER", null]
- disagree J4@1: A = ["LOWER", null]; B = "<missing>"
- disagree J5@0: A = null; B = 4
- disagree J5@1: A = null; B = "<missing>"
- disagree J6@0: A = [[0, false]]; B = [[0, false], [1, false], [2, false]]
- disagree J6@1: A = [[0, false], [1, false]]; B = "<missing>"
- disagree J7@1: A = "SAFETY"; B = "<missing>"
- verification errors A: ["j1: quote not found at protocolSection.statusModule.whyStopped: 'Merck terminated the study for business reasons'", "outcomes judged [0, 1] but the extract asks for [0]", "outcome[0].j2.evidence[0]: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].groups[0].description: '100 mg/[INTERVENTION_1] 40 mg FDC plus placebo'", "outcome[0].j2.evidence[1]: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].description: 'only includes results for [INTERVENTION_1] vs. [INTERVENTION'", "outcome[0].j3: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].analyses[0].nonInferiorityType: 'SUPERIORITY_OR_OTHER'", "outcome[0].j4: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Change From Baseline in Hemoglobin A1C (A1C) at Week 16'", "outcome[0].j7: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Change From Baseline in Hemoglobin A1C (A1C) at Week 16'", "outcome[1]: not a PRIMARY outcome index"]

## NCT01678820
- extract: /home/user/ai-med-research/main/extracts/NCT01678820.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01678820.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01678820.json
- disagree J1.category: A = "ENROLLMENT"; B = "BUSINESS_FUNDING"
- disagree J1.subtype: A = null; B = "EXPLICIT_BUSINESS"
- disagree J2@1: A = "<missing>"; B = ["OG001", ["OG000"], []]
- disagree J3@1: A = "<missing>"; B = "SUPERIORITY"
- disagree J4@0: A = ["HIGHER", null]; B = ["LOWER", null]
- disagree J4@1: A = "<missing>"; B = ["LOWER", null]
- disagree J5@0: A = 14; B = null
- disagree J5@1: A = "<missing>"; B = null
- disagree J6@0: A = [[0, false], [1, false], [2, false]]; B = [[0, false]]
- disagree J6@1: A = "<missing>"; B = [[0, false], [1, false]]
- disagree J7@1: A = "<missing>"; B = "SAFETY"
- verification errors A: ["j1: quote not found at protocolSection.statusModule.whyStopped: 'Insufficient accrual rate'", "outcomes judged [0] but the extract asks for [0, 1]", "outcome[0].j2.evidence[1]: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].groups[1].description: 'Placebo will be administered to patients at the same frequen'", "outcome[0].j5: class_index out of range", "outcome[0].j5: path not shown in the extract: resultsSection.outcomeMeasuresModule.outcomeMeasures[0].classes[14].title", "outcome[0].j4: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].description: 'High scores are indicative of greater memory and learning'", "outcome[0].j6[1]: analysis_index out of range", "outcome[0].j6[2]: analysis_index out of range", "outcome[0].j7: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'California Verbal Learning Test- 2nd Edition (CVLT-II): Lear'"]

## NCT01703208
- extract: /home/user/ai-med-research/main/extracts/NCT01703208.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01703208.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01703208.json
- disagree J7@2: A = "EFFICACY"; B = "SAFETY"

## NCT01751802
- extract: /home/user/ai-med-research/main/extracts/NCT01751802.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01751802.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01751802.json
- disagree J2@0: A = ["OG002", ["OG000", "OG001"], ["OG003"]]; B = [null, ["OG000", "OG001", "OG002", "OG003"], []]
- disagree J3@0: A = "SUPERIORITY"; B = "NO_CONTROL"

## NCT01755702
- extract: /home/user/ai-med-research/main/extracts/NCT01755702.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01755702.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01755702.json
- disagree J2@0: A = ["OG003", ["OG000", "OG001", "OG002"], []]; B = ["OG003", ["OG000"], []]

## NCT01833455
- extract: /home/user/ai-med-research/main/extracts/NCT01833455.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01833455.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01833455.json
- disagree J2@0: A = ["OG002", ["OG000", "OG003"], ["OG001"]]; B = ["OG001", ["OG000", "OG003"], ["OG002"]]

## NCT01891890
- extract: /home/user/ai-med-research/main/extracts/NCT01891890.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01891890.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01891890.json
- disagree J2@0: A = ["OG000", ["OG001", "OG002"], []]; B = [null, ["OG000", "OG001", "OG002"], []]
- disagree J3@0: A = "SUPERIORITY"; B = "NO_CONTROL"

## NCT01917006
- extract: /home/user/ai-med-research/main/extracts/NCT01917006.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01917006.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01917006.json
- disagree J5@0: A = null; B = 1

## NCT01928485
- extract: /home/user/ai-med-research/main/extracts/NCT01928485.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01928485.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01928485.json
- disagree J4@2: A = ["LOWER", null]; B = [null, null]
- disagree J7@2: A = "EFFICACY"; B = "PHARMACOKINETIC"

## NCT01987960
- extract: /home/user/ai-med-research/main/extracts/NCT01987960.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01987960.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01987960.json
- disagree J1.category: A = "OTHER"; B = "ENROLLMENT"

## NCT02168816
- extract: /home/user/ai-med-research/main/extracts/NCT02168816.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02168816.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02168816.json
- disagree J4@0: A = ["HIGHER", 0]; B = ["LOWER", 0]

## NCT02316548
- extract: /home/user/ai-med-research/main/extracts/NCT02316548.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02316548.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02316548.json
- disagree J4@0: A = ["HIGHER", null]; B = ["LOWER", null]

## NCT02401542
- extract: /home/user/ai-med-research/main/extracts/NCT02401542.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02401542.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02401542.json
- disagree J1.subtype: A = "EXPLICIT_BUSINESS"; B = "UNSPECIFIED_SPONSOR_DECISION"

## NCT02519738
- extract: /home/user/ai-med-research/main/extracts/NCT02519738.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02519738.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02519738.json
- disagree J2@0: A = ["OG002", ["OG000", "OG001"], []]; B = ["OG000", ["OG001", "OG002"], []]

## NCT02620384
- extract: /home/user/ai-med-research/main/extracts/NCT02620384.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02620384.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02620384.json
- disagree J1.category: A = "ENROLLMENT"; B = "MIXED"

## NCT02736890
- extract: /home/user/ai-med-research/main/extracts/NCT02736890.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02736890.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02736890.json
- disagree J2@0: A = ["OG001", ["OG000"], []]; B = [null, ["OG000", "OG001"], []]
- disagree J3@0: A = "SUPERIORITY"; B = "NO_CONTROL"
