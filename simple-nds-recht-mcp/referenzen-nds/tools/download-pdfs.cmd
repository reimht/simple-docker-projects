@echo off
setlocal
set /a fehler=0 >nul

call :pdf "https://www.mk.niedersachsen.de/download/151500" "151500_NSchG_2026-08-01.pdf" e3f803a6ff4373ffc0ec1635e2bc76c27c68271d10c43fb9642352dec6bd6870
call :pdf "https://www.mk.niedersachsen.de/download/89923" "89923_BbS-VO_2013-08-01.pdf" e8cd76b1c1ab261b3748ba9e6dcfc3bfbf517239fdd3b8978e050b983f82ff66
call :pdf "https://www.mk.niedersachsen.de/download/118369" "118369_BbS-VO_2016-08-01.pdf" 42b2764c5d97a6c8643636399e4521fc81afbdf3b4ad531249bfa38c7867965c
call :pdf "https://www.mk.niedersachsen.de/download/139917" "139917_BbS-VO_2018-08-01.pdf" 15ab8200accd60ce754d6a2a29ec71c1a82005f1f768aabe42f9372dfc6611fc
call :pdf "https://www.mk.niedersachsen.de/download/162477" "162477_BbS-VO_2020-06-01.pdf" 9b8eaa3c95976463f3424742f4d0b0afc57997b1e664210b7ad0b172db9df831
call :pdf "https://www.mk.niedersachsen.de/download/182741" "182741_BbS-VO_2021-08-01.pdf" fc9aa45cfe4035835325d45b6047d5a007d5d08503e93be69832921a222c2ce8
call :pdf "https://www.mk.niedersachsen.de/download/220431" "220431_BbS-VO_2025-05-28.pdf" 9d5d444f87e8c0e3b6b81efdfae9b7da0c0e3624984c89cf52732ed0557b4051
call :pdf "https://www.mk.niedersachsen.de/download/89924" "89924_EB-BbS_2013-08-01.pdf" bd90d9cc0d99aa4b17f43c93b349cdad529b3b83bf534a4aadc83352da38b0ea
call :pdf "https://www.mk.niedersachsen.de/download/118796" "118796_EB-BbS_2016-08-01.pdf" 4931e77048dfbb322f0251e6f86abea9b8a559edf8f74f7f78c2e9fcff845b6c
call :pdf "https://www.mk.niedersachsen.de/download/162476" "162476_EB-BbS_2018-08-01.pdf" b31fd39eb260bbb0d7b3e5e000843702cc0463b3b128ebf4f421bada58daf043
call :pdf "https://www.mk.niedersachsen.de/download/187026" "187026_EB-BbS_2022-08-01.pdf" 8ef60b62af6c5c93e05f8fdee7448a6b54824c27fa9750ccea337e579595e5df
call :pdf "https://www.mk.niedersachsen.de/download/220432" "220432_EB-BbS_2024-08-01.pdf" d3f10eb743c92cc5e79f26a76492228964821b54281f11e7e889ceb72430c5d3
call :pdf "https://www.mk.niedersachsen.de/download/114633" "114633_BB-GVO_Dokument-2017-01-13.pdf" 364ab039063a38d569ad0379c5eefa2c47cb205b2b79ac923fa8098dd57bbf2e
call :pdf "https://www.mk.niedersachsen.de/download/136513" "136513_VO-GO_2020-03-16_EB-VO-GO_2018-08-01.pdf" e7d0cee273c2199953a2925d53ab2eecd098c6ac83a54f10f19599fc3f4040fa
call :pdf "https://www.mk.niedersachsen.de/download/64007" "64007_VO-GO_2021-02-25_EB-VO-GO_2023-09-01.pdf" 8514150995fa74e609589a2337130e128538d5e679e05229fc27a1704078f8df
call :pdf "https://www.mk.niedersachsen.de/download/110377" "110377_VO-GO_2021-02-25_EB-VO-GO_2025-03-15.pdf" 53219b0636220ade640be8e39b5098315a7134b05e89be8daa6f69de761bb98a
call :pdf "https://www.mk.niedersachsen.de/download/136515" "136515_AVO-GOBAK_2020-03-16_EB-AVO-GOBAK_2018-08-01.pdf" 76c87721113516696c96e09f08ce7cf10a2d0db5ace1a988b2221f18932a852e
call :pdf "https://www.mk.niedersachsen.de/download/64008" "64008_AVO-GOBAK_2021-02-25_EB-AVO-GOBAK_2023-09-01.pdf" a0d927cfcbd4b78a695230368382976d648469cdf62f06879d998529fb67be61
call :pdf "https://www.mk.niedersachsen.de/download/110382" "110382_AVO-GOBAK_2025-03-05_EB-AVO-GOBAK_Dokument-2025-02-23.pdf" 215a99b7b267b75e3f90126da5d237d830725ba9dd0aed62f59e57d490ca9cd5
call :pdf "https://www.mk.niedersachsen.de/download/101996" "101996_SchFRdErl_2015-11-01.pdf" 6213960b4cb6913b62cba17510842082f3d65a2289ee789603a2acefa9354397
call :pdf "https://www.mk.niedersachsen.de/download/176979" "176979_SchFRdErl_Dokument-2023-01-01.pdf" b11d9734e3f1e49ccfdbfe96250a0d0214de5b993b25c694ab451f9f95fa4f90
call :pdf "https://www.mk.niedersachsen.de/download/226234" "226234_EB-SchPflRdErl_2026-01-01.pdf" 8aa634bf01e02609953389ec72766dac406e0e1847e72fe753d52c7e4b3f90b8
call :pdf "https://www.mk.niedersachsen.de/download/91534" "91534_WaffVRdErl_2022-01-01.pdf" 0e0ab0ab3e4fe0070fa0656455eaff1eeb5915c366f5afb31daba45f1811ed9a
call :pdf "https://wordpress.nibis.de/stsghrver/files/2020/09/NSchG.pdf" "NiBiS_NSchG_2020-09-24.pdf" 9c68b46065cdfbf3e99c6354e965f0993939ba3b18663f6f3c9ea39e39fafa54
call :pdf "https://wordpress.nibis.de/stsghrver/files/2021/02/Nds._Schulgesetz_Lesefassung__zuletzt_gendert_durch_Artikel_1_des_Gesetzes_vom_10._Dezember_2020.pdf" "NiBiS_NSchG_2020-12-10.pdf" 0da37131a205339ebfeed306915906d413de05a526dbf3b4623a1fc96eedb39b
call :pdf "https://wordpress.nibis.de/stsghrver/files/2022/01/Nds._Schulgesetz_Lesefassung__zuletzt_gendert_durch_Artikel_12_des_Gesetzes_vom_16._Dezember_2021.pdf" "NiBiS_NSchG_2021-12-16.pdf" 0837bf245d49a6a7de94de4a598fae2c3478f0dcb1347169fcd5bd46c68e8fca
call :pdf "https://wordpress.nibis.de/stsghrver/files/2023/08/Nds._Schulgesetz_zuletzt_gendert_durch_Artikel_8_des_Gesetzes_vom_3._Mai_2023.pdf" "NiBiS_NSchG_2023-05-03.pdf" 341e8e7f4c62a220a1db61f713e204b27a8f0bb9c9399f73dd68f086fe9951f3
call :pdf "https://wordpress.nibis.de/bes/files/2025/08/Schulfahrten.pdf" "NiBiS_SchFRdErl_2023-01-01.pdf" 2369cd5eaa51aaa9b7813212a78bec70c5707d3473dfca9d08f0e581c8e93173
call :pdf "https://wordpress.nibis.de/rsvechelde/files/2023/02/Verbot-des-Mitbringens-von-Waffen.pdf" "NiBiS_WaffVRdErl_2019-07-26.pdf" 84461f08baa39dbe267d365ce2344a40139cea7fa0498bacb57143077ff63579

echo Fertig. Fehler: %fehler%
exit /b %fehler%

:pdf
echo %~2
if exist "%~2" (
    certutil.exe -hashfile "%~2" SHA256 | findstr.exe /i /c:"%~3" >nul
    if errorlevel 1 goto fehler
    exit /b 0
)
curl.exe -fLsS --retry 2 --connect-timeout 20 --max-time 180 -o "%~2.part" "%~1"
if errorlevel 1 goto fehler
certutil.exe -hashfile "%~2.part" SHA256 | findstr.exe /i /c:"%~3" >nul
if errorlevel 1 goto fehler
move /y "%~2.part" "%~2" >nul
if errorlevel 1 goto fehler
exit /b 0

:fehler
echo FEHLER bei Download oder Pruefung von %~2
set /a fehler+=1 >nul
exit /b 1
