"""Build the simulation pages from their sources (one engine, shared by all pages):
- Staging_Per_Target_Full_Flow.html   = full_flow/head.html + engine.js + full_flow/step_wrapper.js + steps.js + view.js + tail.html
- RPA_Sync_Flow_Simulation.html       = rpa_flow/head.html + engine.js + rpa_flow/steps.js + view.js + tail.html
- Staging_To_Upload_Files.html        = staging_to_files/head.html + <script> engine.js + scen.js + view.js </script>
  (also copied to app/public/simulations/staging-upload-files.html for the web menu Master > Staging Upload Files)
engine.js = the rules of SP_STG_WRITE / SP_STG_SYNC / SP_STG_ROLLOVER, the views and the AP POLE check; the SQL Studio data
(sql_studio/engine.js) must be the same file: this script copies it there.
Run: python3 build_pages.py   then the checks in checks/ (Playwright), e.g. node checks/chk3.cjs <page>."""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(SIM, *['..'] * 5))
rd = lambda *p: open(os.path.join(HERE, *p), encoding='utf-8').read().rstrip('\n')
engine = rd('engine.js')
pages = {
    'Staging_Per_Target_Full_Flow.html': '\n'.join([rd('full_flow', 'head.html'), engine, rd('full_flow', 'step_wrapper.js'), rd('full_flow', 'steps.js'),
                                                     rd('full_flow', 'view.js'), rd('full_flow', 'tail.html')]),
    'RPA_Sync_Flow_Simulation.html': '\n'.join([rd('rpa_flow', 'head.html'), engine, rd('rpa_flow', 'steps.js'), rd('rpa_flow', 'view.js'), rd('rpa_flow', 'tail.html')]),
    'Staging_To_Upload_Files.html': '\n'.join([rd('staging_to_files', 'head.html'), '<script>', engine, rd('staging_to_files', 'scen.js'),
                                                rd('staging_to_files', 'view.js'), '</script>']) + '\n',
}
for name, text in pages.items():
    open(os.path.join(SIM, name), 'w', encoding='utf-8').write(text)
    print('built', name)
web = os.path.join(ROOT, 'app', 'public', 'simulations', 'staging-upload-files.html')
if os.path.isdir(os.path.dirname(web)):
    shutil.copy(os.path.join(SIM, 'Staging_To_Upload_Files.html'), web)
    print('copied to app/public/simulations/staging-upload-files.html (raise ?v= in app/src/features/stagingSql/StagingSqlPage.tsx)')
shutil.copy(os.path.join(HERE, 'engine.js'), os.path.join(SIM, 'sql_studio', 'engine.js'))
print('copied engine.js to sql_studio/')
