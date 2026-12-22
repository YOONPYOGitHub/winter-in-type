[![한국어](https://img.shields.io/badge/Language-한국어-blue)](README.ko.md) [![English](https://img.shields.io/badge/Language-English-red)](README.md)

# Winter in Type — 3D ASCII 크리스마스 트리

문자로 만든 **3D 크리스마스 트리**가 자라고 장식되는 모습을 세로 MP4로 렌더링합니다. 화면 아래 코드창은 Python 렌더러가 **실제로 실행한 줄**을 읽기 쉬운 속도로 강조합니다.

<a href="media/preview.png"><img src="media/demo.gif" width="288" alt="문자로 그린 크리스마스 트리가 자라며 불이 켜지고, 코드창이 실제 실행 줄을 따라 움직이는 모습"></a>

**[15초 무음 데모 다운로드](https://github.com/YOONPYOGitHub/winter-in-type/releases/download/v1.0.0/winter-in-type-trace-silent.mp4)** · [고화질 정지 이미지](media/preview.png)

## 주요 기능

- 고정 시드로 생성한 3D 문자 점군, 깊이에 따른 가림과 회전하는 나뭇가지
- 내리는 눈, 눈바닥, 금빛 나선 리본, 장식, 튀어 오르는 선물과 별
- 주요 렌더링 함수에서 실제 실행된 줄을 스크롤 코드창에 표시
- 1080 × 1920, 30 fps 무음 MP4. 렌더링할 때 외부 이미지·음원·네트워크 필요 없음

## 빠른 시작

Python 3.10 이상이 필요합니다. MP4를 만들려면 `libx264`를 지원하는 FFmpeg를 설치하고 `PATH`에 추가하세요. PNG 미리보기에는 FFmpeg가 필요 없습니다. 가상환경에서 실행하는 것을 권장합니다.

```sh
git clone https://github.com/YOONPYOGitHub/winter-in-type.git
cd winter-in-type
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python winter_tree_trace.py --preview --preview-dir frames
python winter_tree_trace.py --output winter-in-type-trace-silent.mp4
```

Roboto Mono를 포함하므로 시스템 글꼴이 필요하지 않습니다. 다른 고정폭 글꼴을 쓰려면 `WINTER_FONT`에 파일 경로를 지정하세요. macOS와 Python 3.12에서 실행을 확인했습니다.

상대 경로는 명령을 실행한 디렉터리 기준입니다. 기존 파일은 `--overwrite`를 명시한 경우에만 덮어씁니다. 덮어쓰기 방지 모드에서는 하드 링크를 지원하는 로컬 저장 경로를 사용하세요. 기본 동작을 점검하려면 `python -m unittest discover -s tests -v`를 실행하세요.

색상은 `BULB`, `ORN_COLOR`에서, 효과 타이밍은 각 렌더링 함수에서 수정할 수 있습니다. 효과의 시작 시점을 바꿀 때는 `STAGES`의 시간도 함께 조정하면 코드창이 맞춰서 움직입니다.

## 라이선스

프로젝트 코드: [MIT](LICENSE). 포함된 Roboto Mono: [SIL Open Font License 1.1](fonts/OFL.txt).

변형 작품은 [Issues](https://github.com/YOONPYOGitHub/winter-in-type/issues)에 공유해 주세요.
