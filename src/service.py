from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from pyhwpx import Hwp


@dataclass
class ServiceResult:
    """
    MCP 도구 응답을 일관된 형태로 만들기 위한 결과 객체.

    Attributes:
        ok: 작업 성공 여부
        message: 사람에게 보여줄 간단한 결과 메시지
        data: 선택 데이터(상태 정보, 경로 등)
    """

    ok: bool
    message: str
    data: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"ok": self.ok, "message": self.message}
        if self.data is not None:
            payload["data"] = self.data
        return payload


class HwpSessionService:
    """
    pyhwpx.Hwp 인스턴스 1개를 세션처럼 관리하는 서비스 클래스.

    이 클래스의 목적은 단순하다:
    1) 한글 연결/해제
    2) 문서 열기/텍스트 입력/저장
    3) 상태 조회

    MCP 툴 함수에서는 이 클래스만 호출하도록 만들어
    도구 레이어와 한글 제어 로직을 분리한다.
    """

    def __init__(self) -> None:
        """
        서비스 시작 시에는 한글 연결이 없는 상태로 초기화한다.
        """
        self._hwp: Optional[Any] = None

    @property
    def is_connected(self) -> bool:
        """
        현재 한글 세션이 연결되어 있는지 알려준다.
        """
        return self._hwp is not None

    def connect(
        self,
        *,
        new: bool = False,
        visible: bool = True,
        register_module: bool = True,
    ) -> ServiceResult:
        """
        한글(HWP) 프로그램에 연결한다.

        Args:
            new: True면 새 인스턴스를 열고, False면 기존 열린 창 연결을 우선 시도한다.
            visible: 한글 창 표시 여부.
            register_module: 보안 모듈 자동 등록 여부.

        Returns:
            ServiceResult: 연결 결과
        """
        # fail-fast: 연결 실패는 상위에서 바로 예외로 확인한다.
        self._hwp = Hwp(new=new, visible=visible, register_module=register_module)
        return ServiceResult(
            ok=True,
            message="한글 연결 성공",
            data=self._build_status_data(),
        )

    def get_status(self) -> ServiceResult:
        """
        현재 세션 연결 상태와 활성 문서 요약 정보를 반환한다.

        Returns:
            ServiceResult: 연결 상태/활성 문서 정보
        """
        return ServiceResult(
            ok=self.is_connected,
            message="연결됨" if self.is_connected else "연결 안 됨",
            data=self._build_status_data(),
        )

    def list_docs(self) -> ServiceResult:
        """
        현재 열린 문서 목록을 0-based 인덱스로 반환한다.

        Returns:
            ServiceResult: 문서 목록 결과
        """
        hwp = self._require_connection()
        docs_obj = hwp.XHwpDocuments
        count = docs_obj.Count
        active_document_id = docs_obj.Active_XHwpDocument.DocumentID if count > 0 else None

        docs = []
        for idx in range(count):
            doc = docs_obj[idx]
            docs.append(
                {
                    "index": idx,
                    "document_id": doc.DocumentID,
                    "full_name": doc.FullName or "",
                    "modified": bool(doc.Modified),
                    "is_active": doc.DocumentID == active_document_id,
                }
            )

        return ServiceResult(
            ok=True,
            message="문서 목록 조회 성공",
            data={"docs": docs, "count": count},
        )

    def switch_doc(self, index: int) -> ServiceResult:
        """
        지정한 인덱스의 문서를 활성 문서로 전환한다.

        Args:
            index: 0-based 문서 인덱스

        Returns:
            ServiceResult: 전환 결과
        """
        hwp = self._require_connection()
        docs_obj = hwp.XHwpDocuments
        count = docs_obj.Count
        if index < 0 or index >= count:
            return ServiceResult(
                ok=False,
                message="문서 인덱스 범위 오류",
                data={"index": index, "count": count},
            )

        docs_obj[index].SetActive_XHwpDocument()
        return ServiceResult(
            ok=True,
            message="문서 전환 성공",
            data=self._build_status_data(),
        )

    def add_tab(self) -> ServiceResult:
        """
        현재 한글 창에 새 탭 문서를 추가한다.

        Returns:
            ServiceResult: 추가 결과
        """
        hwp = self._require_connection()
        hwp.add_tab()
        return ServiceResult(
            ok=True,
            message="새 탭 추가 성공",
            data=self._build_status_data(),
        )

    def add_doc(self) -> ServiceResult:
        """
        새 문서 창을 추가한다.

        Returns:
            ServiceResult: 추가 결과
        """
        hwp = self._require_connection()
        hwp.add_doc()
        return ServiceResult(
            ok=True,
            message="새 문서 창 추가 성공",
            data=self._build_status_data(),
        )

    def close_current(self, save: bool = False) -> ServiceResult:
        """
        현재 활성 문서를 닫는다.

        Args:
            save: True면 닫기 전에 저장 시도

        Returns:
            ServiceResult: 닫기 결과
        """
        hwp = self._require_connection()
        if save:
            hwp.save()
        hwp.XHwpDocuments.Close(isDirty=False)
        return ServiceResult(
            ok=True,
            message="현재 문서 닫기 성공",
            data=self._build_status_data(),
        )

    def open_document(self, path: str, format: str = "", arg: str = "") -> ServiceResult:
        """
        문서를 연다.

        Args:
            path: 문서 경로
            format: 파일 형식(빈 문자열이면 자동 감지)
            arg: 한글 Open 옵션 문자열

        Returns:
            ServiceResult: 열기 결과
        """
        hwp = self._require_connection()
        result = hwp.open(filename=path, format=format, arg=arg)
        if not result:
            return ServiceResult(ok=False, message="문서 열기 실패", data={"path": path})
        return ServiceResult(
            ok=True,
            message="문서 열기 성공",
            data=self._build_status_data(extra={"path": path}),
        )

    def insert_text(self, text: str) -> ServiceResult:
        """
        현재 커서 위치에 텍스트를 삽입한다.

        Args:
            text: 삽입할 문자열

        Returns:
            ServiceResult: 입력 결과
        """
        hwp = self._require_connection()
        result = hwp.insert_text(text)
        if not result:
            return ServiceResult(ok=False, message="텍스트 삽입 실패")
        return ServiceResult(ok=True, message="텍스트 삽입 성공")

    def save_as(self, path: str, format: str = "HWP", arg: str = "") -> ServiceResult:
        """
        현재 문서를 다른 이름으로 저장한다.

        Args:
            path: 저장 경로
            format: 저장 형식
            arg: 한글 SaveAs 옵션 문자열

        Returns:
            ServiceResult: 저장 결과
        """
        hwp = self._require_connection()
        result = hwp.save_as(path=path, format=format, arg=arg)
        if not result:
            return ServiceResult(ok=False, message="저장 실패", data={"path": path})
        return ServiceResult(ok=True, message="저장 성공", data={"path": path})

    def quit(self, save: bool = False) -> ServiceResult:
        """
        한글 프로그램을 종료한다.

        Args:
            save: 종료 전에 저장할지 여부

        Returns:
            ServiceResult: 종료 결과
        """
        hwp = self._require_connection()
        hwp.quit(save=save)
        self._hwp = None
        return ServiceResult(ok=True, message="한글 종료 성공")

    def _require_connection(self) -> Any:
        """
        연결이 필요한 작업 전에 호출하는 내부 함수.

        Returns:
            Any: 연결된 pyhwpx.Hwp 객체

        Raises:
            RuntimeError: 연결이 없는 상태에서 작업을 호출한 경우
        """
        if self._hwp is None:
            raise RuntimeError("한글이 연결되지 않았어. 먼저 hwp_connect를 실행해줘.")
        return self._hwp

    def _build_status_data(self, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        현재 상태를 MCP 응답용 딕셔너리로 만든다.

        Args:
            extra: 추가로 합칠 데이터

        Returns:
            Dict[str, Any]: 상태 데이터

        TODO: [추후 개선] 여러 한글 창/문서 탭 목록까지 반환하도록 확장
        """
        status: Dict[str, Any] = {
            "connected": self.is_connected,
            "count": 0,
            "active_document_id": None,
            "active_full_name": "",
            "full_name": "",
        }

        if self._hwp is not None:
            docs_obj = self._hwp.XHwpDocuments
            count = docs_obj.Count
            status["count"] = count
            status["title"] = self._hwp.get_title()
            status["current_page"] = self._hwp.current_page
            if count > 0:
                active_doc = docs_obj.Active_XHwpDocument
                active_full_name = active_doc.FullName or ""
                status["active_document_id"] = active_doc.DocumentID
                status["active_full_name"] = active_full_name
                # 기존 키 호환성 유지
                status["full_name"] = active_full_name

        if extra:
            status.update(extra)
        return status
