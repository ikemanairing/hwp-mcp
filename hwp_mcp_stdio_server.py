#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
hwp-mcp-v2 MCP 서버 엔트리포인트.

역할은 단순하다.
1) MCP 도구 함수 이름을 정의하고
2) 실제 작업은 service 객체로 위임한다.
"""

from mcp.server.fastmcp import FastMCP

from src.service import HwpSessionService

mcp = FastMCP(
    "hwp-mcp-v2",
    instructions="pyhwpx 기반 한글(HWP) 자동화 MCP 서버",
)

service = HwpSessionService()


@mcp.tool()
def hwp_connect(new: bool = False, visible: bool = True, register_module: bool = True) -> dict:
    """
    한글(HWP) 프로그램에 연결한다.

    Args:
        new: True면 새 한글 인스턴스를 만든다. False면 열린 창 연결을 우선 시도한다.
        visible: 한글 창 표시 여부.
        register_module: 보안 모듈 자동 등록 여부.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.connect(
        new=new,
        visible=visible,
        register_module=register_module,
    ).to_dict()


@mcp.tool()
def hwp_status() -> dict:
    """
    현재 연결 상태와 활성 문서 요약 정보를 조회한다.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.get_status().to_dict()


@mcp.tool()
def hwp_list_docs() -> dict:
    """
    현재 열린 문서 목록을 조회한다.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.list_docs().to_dict()


@mcp.tool()
def hwp_switch_doc(index: int) -> dict:
    """
    문서 인덱스를 기준으로 활성 문서를 전환한다.

    Args:
        index: 0-based 문서 인덱스.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.switch_doc(index=index).to_dict()


@mcp.tool()
def hwp_add_tab() -> dict:
    """
    현재 창에 새 탭 문서를 추가한다.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.add_tab().to_dict()


@mcp.tool()
def hwp_add_doc() -> dict:
    """
    새 문서 창을 추가한다.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.add_doc().to_dict()


@mcp.tool()
def hwp_close_current(save: bool = False) -> dict:
    """
    현재 활성 문서를 닫는다.

    Args:
        save: True면 닫기 전에 저장한다.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.close_current(save=save).to_dict()


@mcp.tool()
def hwp_open(path: str, format: str = "", arg: str = "") -> dict:
    """
    지정한 경로의 문서를 연다.

    Args:
        path: 열 문서 경로.
        format: 파일 형식(빈 문자열이면 자동 감지).
        arg: 한글 Open 옵션 문자열.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.open_document(path=path, format=format, arg=arg).to_dict()


@mcp.tool()
def hwp_insert_text(text: str) -> dict:
    """
    현재 커서 위치에 텍스트를 입력한다.

    Args:
        text: 삽입할 문자열.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.insert_text(text=text).to_dict()


@mcp.tool()
def hwp_save_as(path: str, format: str = "HWP", arg: str = "") -> dict:
    """
    현재 문서를 다른 이름으로 저장한다.

    Args:
        path: 저장 경로.
        format: 저장 포맷(기본값 HWP).
        arg: 한글 SaveAs 옵션 문자열.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.save_as(path=path, format=format, arg=arg).to_dict()


@mcp.tool()
def hwp_quit(save: bool = False) -> dict:
    """
    한글 프로그램을 종료한다.

    Args:
        save: 종료 전 저장 여부.

    Returns:
        dict: 공통 응답 포맷 (`ok`, `message`, `data`)
    """
    return service.quit(save=save).to_dict()


def main() -> None:
    """
    stdio 전송방식으로 MCP 서버를 실행한다.
    """
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
