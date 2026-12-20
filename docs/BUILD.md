# 재빌드

## 준비물

- Python 3.11 이상
- `numpy`, `Pillow`, `opencv-python`, `scipy` (`pip install numpy pillow opencv-python scipy`)
- Dolphin에 들어 있는 `DolphinTool.exe`
- .NET SDK 6 이상 (AKLZ 압축 도구 `tools/aklzc`를 처음 한 번 빌드할 때)
- 원본 일본판 GEAJ8P 디스크(RVZ 또는 ISO)
  - ISO로 바꿨을 때 MD5가 `325f0955cfd8324b96ef56ddeb82f29f`이어야 합니다.
- 글꼴(`docs/FONT_CREDITS.md`). 저장소 최상위나 `fonts/` 폴더에 둡니다.
- (배포 파일을 만들 때) xdelta3

## 순서

```powershell
python tools/prepare.py '.\Eternal Arcadia Legends (Japan).rvz' 'C:\Dolphin\DolphinTool.exe'
```

이 명령이 하는 일은 다음과 같습니다.
1. 원본을 `orig.iso`로 변환하고 MD5를 확인합니다.
2. 디스크 파일을 `ext/`에 풉니다.
3. `tools/aklzc`를 빌드해 `tools/bin/aklzc.exe`를 만들고, AKLZ로 압축된 파일을 모두 풀어 `dec/`에 둡니다.
4. 대사 원문 표(`text/sct.json`), 실행파일 문자열 표(`text/dol.json`), 적 이름 표(`text/enemy.json`), 텍스처 색인(`text/texindex.json`)을 만듭니다.

```powershell
python tools/build.py
```

- 대사·적 이름·실행파일 문자열·글꼴·그림 글자를 바꾸고, 원본 ISO를 복사해 바뀐 파일을 다시 써 넣어 `Eternal Arcadia Legends (Japan) [KOR].iso`를 만듭니다.
  - 출력 경로는 환경 변수 `OUT_ISO`로 바꿀 수 있습니다.
  - 마지막에 `tools/patch_extra2.py`가 적 이름 카드·함선 이름판·자막 텍스처를 ISO 안의 모든 사본에 적용합니다.
- 칸 크기를 넘는 문장이 있으면 보고서에 `OVER`/`DOLOVER`/`ENOVER`로 나옵니다. v1.1은 0건입니다.
- `python tools/check_iso.py <결과 ISO>`로 바뀐 파일의 크기와 압축 상태를 검사합니다. 마지막 줄이 `bad 0`이어야 합니다.
- 결과 ISO의 SHA-1이 `README.md` 표의 값과 같으면 배포판과 같습니다.

## 배포 파일 만들기

```powershell
xdelta3 -e -0 -S none -A -s orig.iso 'Eternal Arcadia Legends (Japan) [KOR].iso' Eternal_Arcadia_Legends_GC_KO_v1.1.xdelta
```

## 테스트 도구

- `tools/emu.py`, `tools/dsu.py`: Dolphin을 화면 밖에서 띄우고 가상 패드(DSU)로 조작해 스크린샷을 찍습니다. Dolphin 경로는 환경 변수 `DOLPHIN`으로 지정합니다.
- `tools/dumptex.py`, `tools/texview.py`, `tools/texcopies.py`: 텍스처를 PNG로 꺼내 보거나 같은 텍스처의 사본 위치를 찾습니다.
- `tools/check.py`: 번역 파일의 제어 명령·길이를 검사합니다.
