# Adjudication task w2-2 (19 files)

## NCT01925950
- extract: /home/user/ai-med-research/main/extracts/NCT01925950.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT01925950.json
- B: /home/user/ai-med-research/main/judgments/B/NCT01925950.json
- disagree J1.category: A = "BUSINESS_FUNDING"; B = "ENROLLMENT"
- disagree J1.subtype: A = "EXPLICIT_BUSINESS"; B = null
- disagree J2@0: A = ["OG004", ["OG000", "OG001", "OG002", "OG003"], []]; B = ["OG000", ["OG001"], []]
- disagree J2@1: A = ["OG004", ["OG000", "OG001", "OG002", "OG003"], []]; B = "<missing>"
- disagree J2@2: A = ["OG004", ["OG000", "OG001", "OG002", "OG003"], []]; B = "<missing>"
- disagree J3@1: A = "SUPERIORITY"; B = "<missing>"
- disagree J3@2: A = "SUPERIORITY"; B = "<missing>"
- disagree J4@1: A = ["LOWER", null]; B = "<missing>"
- disagree J4@2: A = ["LOWER", null]; B = "<missing>"
- disagree J5@1: A = null; B = "<missing>"
- disagree J5@2: A = null; B = "<missing>"
- disagree J6@1: A = []; B = "<missing>"
- disagree J6@2: A = []; B = "<missing>"
- disagree J7@1: A = "SAFETY"; B = "<missing>"
- disagree J7@2: A = "SAFETY"; B = "<missing>"
- verification errors A: ["j1: quote not found at protocolSection.statusModule.whyStopped: 'Sponsor decision based on portfolio prioritization'", "outcomes judged [0, 1, 2] but the extract asks for [0]", "outcome[0].j2: unknown group ids ['OG002', 'OG003', 'OG004']", "outcome[0].j2.evidence[0]: path not shown in the extract: resultsSection.outcomeMeasuresModule.outcomeMeasures[0].groups[4].description", "outcome[0].j4: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Complete Remission Rate'", "outcome[0].j7: quote not found at resultsSection.outcomeMeasuresModule.outcomeMeasures[0].title: 'Complete Remission Rate'", "outcome[1]: not a PRIMARY outcome index", "outcome[2]: not a PRIMARY outcome index"]

## NCT02010203
- extract: /home/user/ai-med-research/main/extracts/NCT02010203.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02010203.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02010203.json
- disagree J2@1: A = ["OG002", ["OG000", "OG001", "OG003"], []]; B = ["OG002", ["OG000", "OG001"], []]

## NCT02065336
- extract: /home/user/ai-med-research/main/extracts/NCT02065336.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02065336.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02065336.json
- disagree J2@0: A = ["OG007", ["OG000", "OG001", "OG002", "OG003", "OG004", "OG005", "OG006"], []]; B = ["OG007", ["OG000", "OG001", "OG002", "OG003", "OG004"], []]

## NCT02155309
- extract: /home/user/ai-med-research/main/extracts/NCT02155309.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02155309.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02155309.json
- disagree J2@0: A = [null, ["OG000", "OG001"], []]; B = [null, ["OG001"], []]

## NCT02201524
- extract: /home/user/ai-med-research/main/extracts/NCT02201524.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02201524.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02201524.json
- disagree J5@0: A = null; B = 1

## NCT02246920
- extract: /home/user/ai-med-research/main/extracts/NCT02246920.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02246920.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02246920.json
- disagree J2@0: A = ["OG001", ["OG000"], []]; B = ["OG002", ["OG000"], []]

## NCT02285855
- extract: /home/user/ai-med-research/main/extracts/NCT02285855.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02285855.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02285855.json
- disagree J4@0: A = ["HIGHER", null]; B = ["HIGHER", 1]
- disagree J5@0: A = null; B = 1
- verification errors B: ["outcome[0].j4: favorable_category_index out of range"]

## NCT02349633
- extract: /home/user/ai-med-research/main/extracts/NCT02349633.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02349633.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02349633.json
- disagree J2@0: A = [null, ["OG000", "OG001", "OG002", "OG003", "OG004", "OG005", "OG006", "OG007", "OG008"], []]; B = [null, ["OG000", "OG001", "OG002", "OG003", "OG004", "OG005", "OG006", "OG007", "OG008", "OG009"], []]

## NCT02356900
- extract: /home/user/ai-med-research/main/extracts/NCT02356900.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02356900.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02356900.json
- disagree J7@0: A = "OTHER"; B = "EFFICACY"
- disagree J7@1: A = "OTHER"; B = "EFFICACY"

## NCT02410343
- extract: /home/user/ai-med-research/main/extracts/NCT02410343.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02410343.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02410343.json
- disagree J5@0: A = 2; B = 1

## NCT02441309
- extract: /home/user/ai-med-research/main/extracts/NCT02441309.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02441309.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02441309.json
- disagree J2@1: A = [null, ["OG000", "OG001", "OG002"], []]; B = ["OG001", ["OG000", "OG002"], []]
- disagree J3@1: A = "NO_CONTROL"; B = "SUPERIORITY"

## NCT02466243
- extract: /home/user/ai-med-research/main/extracts/NCT02466243.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02466243.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02466243.json
- disagree J4@1: A = ["LOWER", null]; B = ["LOWER", 4]

## NCT02470585
- extract: /home/user/ai-med-research/main/extracts/NCT02470585.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02470585.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02470585.json
- disagree J2@0: A = ["OG000", ["OG002"], []]; B = ["OG000", ["OG001", "OG002"], []]
- disagree J2@1: A = ["OG000", ["OG002"], []]; B = ["OG000", ["OG001", "OG002"], []]
- disagree J2@2: A = ["OG000", ["OG002"], []]; B = ["OG000", ["OG001", "OG002"], []]

## NCT02586012
- extract: /home/user/ai-med-research/main/extracts/NCT02586012.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02586012.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02586012.json
- disagree J2@0: A = ["OG001", ["OG000"], []]; B = [null, ["OG000", "OG001"], []]
- disagree J3@0: A = "SUPERIORITY"; B = "NO_CONTROL"

## NCT02762266
- extract: /home/user/ai-med-research/main/extracts/NCT02762266.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02762266.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02762266.json
- disagree J1.subtype: A = "EXPLICIT_BUSINESS"; B = "FUNDING"

## NCT02801617
- extract: /home/user/ai-med-research/main/extracts/NCT02801617.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02801617.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02801617.json
- disagree J1.category: A = "OTHER"; B = "ENROLLMENT"
- disagree J2@0: A = ["OG001", ["OG000"], []]; B = [null, ["OG000", "OG001"], []]
- disagree J3@0: A = "NON_INFERIORITY"; B = "NO_CONTROL"

## NCT02850081
- extract: /home/user/ai-med-research/main/extracts/NCT02850081.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02850081.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02850081.json
- disagree J2@0: A = ["OG002", ["OG003"], []]; B = [null, ["OG001", "OG002", "OG003"], []]
- disagree J3@0: A = "SUPERIORITY"; B = "NO_CONTROL"

## NCT02864953
- extract: /home/user/ai-med-research/main/extracts/NCT02864953.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02864953.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02864953.json
- disagree J4@0: A = ["HIGHER", 0]; B = ["LOWER", null]

## NCT02901067
- extract: /home/user/ai-med-research/main/extracts/NCT02901067.txt
- A: /home/user/ai-med-research/main/judgments/A/NCT02901067.json
- B: /home/user/ai-med-research/main/judgments/B/NCT02901067.json
- disagree J1.category: A = "OTHER"; B = "ENROLLMENT"
