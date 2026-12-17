# 뜨개 도안 뷰어 (KnitViewer)

뜨개 도안 PDF에 반투명 안내선을 그어 진행 상황을 표시하는 PC 프로그램입니다.
도안마다 프로젝트로 만들어 안내선·보던 페이지·확대 상태를 따로 저장합니다.

- Windows: `pyinstaller --onefile --windowed --name KnitViewer --icon icon.ico --add-data "web;web" app.py`
- macOS: GitHub Actions(`.github/workflows/build.yml`)로 빌드

PDF 표시에 [pdf.js](https://github.com/mozilla/pdf.js) 3.11.174 (Apache License 2.0)를 사용합니다.
