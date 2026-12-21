"""Наскрізні тести командного інтерфейсу."""

import json
import pytest
from tests.variant import RAW_ITEMS, QUERY, TODAY

def test_version(cli) -> None: assert cli("--version").out.strip()=="planner 1.0.0"
def test_help(cli) -> None: assert cli("--help").code==0
@pytest.mark.parametrize("command",["done","cancel","reopen"])
def test_change_commands(cli,data_file,command: str) -> None:
    cli("--storage","memory","import",str(data_file)); result=cli("--storage","memory",command,"1"); assert result.code in (0,1)
def test_import_bad_line(cli,data_file,env) -> None:
    result=cli("--storage","memory","import",str(data_file)); assert "пропущено: 1" in result.out
def test_add_and_list(cli) -> None:
    assert cli("--storage","memory","add","Тест","-c","інше","-a","5").code==0
    assert "Тест" in cli("--storage","memory","list").out
def test_stats(cli,data_file) -> None:
    cli("--storage","memory","import",str(data_file)); assert "Записів:" in cli("--storage","memory","stats").out
def test_export(cli) -> None:
    cli("--storage","memory","add","Тест","-c","інше","-a","5"); assert "Тест" in cli("--storage","memory","export","csv").out
def test_missing_remove(cli) -> None: assert cli("--storage","memory","remove","999","--yes").code==1
def test_invalid_args(cli) -> None: assert cli("unknown").code==2
def test_empty_list(cli) -> None: assert cli("--storage","memory","list").code==0
def test_database_created_in_data_dir(cli,env) -> None:
    cli("add","Тест","-c","інше","-a","5"); from pathlib import Path; assert (Path(env["LOCALAPPDATA"])/"planner"/"planner.db").exists()
@pytest.mark.parametrize("n",range(1,6))
def test_add_many(cli,n: int) -> None:
    for i in range(n): assert cli("--storage","memory","add",f"Запис {i}","-c","тест","-a","10").code==0
