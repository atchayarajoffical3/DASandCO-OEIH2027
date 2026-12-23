# needs: SKILL=<pptx skill dir>, node with pptxgenjs, LibreOffice
node docs/build_deck.js && python $SKILL/scripts/office/soffice.py --headless --convert-to pdf --outdir docs/out docs/out/DAS_AND_CO_GrievanceGuard_AI_Stage2_Final.pptx >/dev/null
