# Adjudication task w2-1 (19 files)

## NCT00044083
- extract: /home/user/ai-med-research/main/extracts/NCT00044083.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00044083.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00044083.json
- disagree J2@1: A = [null, [], []]; B = ["OG001", [], []]
- disagree J2@2: A = ["OG000", ["OG001", "OG003"], ["OG002"]]; B = ["OG002", ["OG003"], []]
- disagree J3@1: A = "NO_CONTROL"; B = "SUPERIORITY"
- disagree J7@1: A = "OTHER"; B = "EFFICACY"
- disagree J7@2: A = "PHARMACOKINETIC"; B = "EFFICACY"
- verification errors A: ["outcome[1].j3: evidence missing"]

## NCT00109577
- extract: /home/user/ai-med-research/main/extracts/NCT00109577.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00109577.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00109577.json
- disagree J1.category: A = "ENROLLMENT"; B = "DATA_LINKED"

## NCT00282971
- extract: /home/user/ai-med-research/main/extracts/NCT00282971.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00282971.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00282971.json
- disagree J5@0: A = 2; B = 3

## NCT00506675
- extract: /home/user/ai-med-research/main/extracts/NCT00506675.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00506675.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00506675.json
- disagree J4@0: A = ["LOWER", 9]; B = ["HIGHER", 9]
- verification errors A: ["outcome[0].j4: favorable_category_index out of range", "outcome[2].j4: favorable_category_index out of range"]
- verification errors B: ["outcome[0].j4: favorable_category_index out of range", "outcome[2].j4: favorable_category_index out of range"]

## NCT00514917
- extract: /home/user/ai-med-research/main/extracts/NCT00514917.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00514917.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00514917.json
- disagree J1.subtype: A = "EXPLICIT_BUSINESS"; B = "UNSPECIFIED_SPONSOR_DECISION"
- disagree J2@0: A = ["OG000", ["OG001", "OG002", "OG003"], []]; B = ["OG001", ["OG000"], []]
- disagree J4@0: A = ["LOWER", null]; B = ["HIGHER", null]
- disagree J6@0: A = []; B = [[0, false]]
- verification errors A: ["j1: quote not found at protocolSection.statusModule.whyStopped: 'changing sponsor priorities'", "outcome[0].j2: unknown group ids ['OG002', 'OG003']", "outcome[0].j2.evidence[0]: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].groups[0].description: 'participants did not receive any study drug treatment'", "outcome[0].j4: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Target Vessel Revascularization at 9 Months'", "outcome[0].j7: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Target Vessel Revascularization at 9 Months'"]

## NCT00518284
- extract: /home/user/ai-med-research/main/extracts/NCT00518284.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00518284.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00518284.json
- disagree J1.subtype: A = "UNSPECIFIED_SPONSOR_DECISION"; B = "EXPLICIT_BUSINESS"
- disagree J2@0: A = ["OG001", ["OG000"], []]; B = ["OG000", ["OG001", "OG002", "OG003"], []]
- disagree J4@0: A = ["HIGHER", null]; B = ["LOWER", null]
- disagree J6@0: A = [[0, false]]; B = []
- verification errors A: ["j1: quote not found at protocolSection.statusModule.whyStopped: 'Company decision to discontinue the study'", "outcome[0].j2.evidence[0]: path not shown in the extract: resultsSection.outcomeMeasuresModule.outcomeMeasures[0].analyses[0].estimateComment", "outcome[0].j3: path not shown in the extract: resultsSection.outcomeMeasuresModule.outcomeMeasures[0].analyses[0].nonInferiorityType", "outcome[0].j4: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Median Progression-Free Survival (PFS)'", "outcome[0].j6[0]: analysis_index out of range", "outcome[0].j7: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Median Progression-Free Survival (PFS)'"]

## NCT00624520
- extract: /home/user/ai-med-research/main/extracts/NCT00624520.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00624520.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00624520.json
- disagree J1.category: A = "DATA_LINKED"; B = "ENROLLMENT"

## NCT00633477
- extract: /home/user/ai-med-research/main/extracts/NCT00633477.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT00633477.json
- B: /home/user/ai-med-research/main/judgments/B/NCT00633477.json
- disagree J4@1: A = ["HIGHER", 0]; B = ["LOWER", 0]

## NCT01111292
- extract: /home/user/ai-med-research/main/extracts/NCT01111292.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01111292.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01111292.json
- disagree J4@0: A = [null, null]; B = ["LOWER", null]
- disagree J5@0: A = null; B = 1
- disagree J7@0: A = "PHARMACOKINETIC"; B = "EFFICACY"

## NCT01111565
- extract: /home/user/ai-med-research/main/extracts/NCT01111565.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01111565.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01111565.json
- disagree J2@0: A = ["OG001", ["OG000", "OG002"], []]; B = ["OG001", ["OG000"], []]

## NCT01215136
- extract: /home/user/ai-med-research/main/extracts/NCT01215136.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01215136.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01215136.json
- disagree J2@0: A = ["OG000", ["OG001"], []]; B = [null, ["OG000", "OG001"], []]
- disagree J3@0: A = "SUPERIORITY"; B = "NO_CONTROL"

## NCT01248130
- extract: /home/user/ai-med-research/main/extracts/NCT01248130.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01248130.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01248130.json
- disagree J1.category: A = "OTHER"; B = "ENROLLMENT"

## NCT01271907
- extract: /home/user/ai-med-research/main/extracts/NCT01271907.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01271907.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01271907.json
- disagree J1.subtype: A = "EXPLICIT_BUSINESS"; B = "UNSPECIFIED_SPONSOR_DECISION"

## NCT01477853
- extract: /home/user/ai-med-research/main/extracts/NCT01477853.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01477853.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01477853.json
- disagree J2@0: A = ["OG001", ["OG000", "OG002"], []]; B = ["OG001", ["OG002"], []]
- disagree J2@1: A = ["OG001", ["OG000", "OG002"], []]; B = ["OG000", ["OG002"], []]

## NCT01598896
- extract: /home/user/ai-med-research/main/extracts/NCT01598896.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01598896.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01598896.json
- disagree J1.category: A = "ENROLLMENT"; B = "MIXED"

## NCT01602315
- extract: /home/user/ai-med-research/main/extracts/NCT01602315.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01602315.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01602315.json
- disagree J4@3: A = ["HIGHER", null]; B = ["HIGHER", 2]
- verification errors B: ["outcome[3].j4: favorable_category_index out of range"]

## NCT01789047
- extract: /home/user/ai-med-research/main/extracts/NCT01789047.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01789047.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01789047.json
- disagree J1.subtype: A = "UNSPECIFIED_SPONSOR_DECISION"; B = "FUNDING"

## NCT01921751
- extract: /home/user/ai-med-research/main/extracts/NCT01921751.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01921751.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01921751.json
- disagree J1.category: A = "OTHER"; B = "ENROLLMENT"

## NCT01925612
- extract: /home/user/ai-med-research/main/extracts/NCT01925612.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01925612.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01925612.json
- disagree J1.category: A = "ENROLLMENT"; B = "BUSINESS_FUNDING"
- disagree J1.subtype: A = null; B = "EXPLICIT_BUSINESS"
- disagree J2@0: A = ["OG000", ["OG001"], []]; B = ["OG004", ["OG000", "OG001", "OG002", "OG003"], []]
- disagree J2@1: A = "<missing>"; B = ["OG004", ["OG000", "OG001", "OG002", "OG003"], []]
- disagree J2@2: A = "<missing>"; B = ["OG004", ["OG000", "OG001", "OG002", "OG003"], []]
- disagree J3@1: A = "<missing>"; B = "SUPERIORITY"
- disagree J3@2: A = "<missing>"; B = "SUPERIORITY"
- disagree J4@1: A = "<missing>"; B = ["LOWER", null]
- disagree J4@2: A = "<missing>"; B = ["LOWER", null]
- disagree J5@1: A = "<missing>"; B = null
- disagree J5@2: A = "<missing>"; B = null
- disagree J6@1: A = "<missing>"; B = []
- disagree J6@2: A = "<missing>"; B = []
- disagree J7@1: A = "<missing>"; B = "SAFETY"
- disagree J7@2: A = "<missing>"; B = "SAFETY"
- verification errors A: ["j1: quote not found at protocolSection.statusModule.whyStopped: 'stopped due to patient enrollment challenges'", "outcomes judged [0] but the extract asks for [0, 1, 2]", "outcome[0].j2.evidence[0]: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].groups[0].title: 'Placebo'", "outcome[0].j4: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].description: 'A CR will be defined as a composite score of 0.'", "outcome[0].j7: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Graft-vs-Host Disease (GVHD) Symptoms'"]
