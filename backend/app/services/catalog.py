"""The list of job roles and topics the app supports."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Role:
    id: str
    name: str
    description: str


@dataclass(frozen=True)
class Topic:
    id: str
    name: str
    description: str
    role_ids: tuple[str, ...]


ROLES: list[Role] = [
    Role(
        id="python-developer",
        name="Python Developer",
        description="Backend and general-purpose Python development interviews.",
    ),
]

TOPICS: list[Topic] = [
    Topic(
        id="python",
        name="Python",
        description="Core Python: data types, functions, decorators, generators, error handling",
        role_ids=("python-developer",),
    ),
    Topic(
        id="oop",
        name="OOP",
        description="Object-oriented programming in Python: classes, inheritance, polymorphism, encapsulation",
        role_ids=("python-developer",),
    ),
    Topic(
        id="sql",
        name="SQL",
        description="SQL queries, joins, indexes, aggregation, subqueries",
        role_ids=("python-developer",),
    ),
    Topic(
        id="dbms",
        name="DBMS",
        description="Database concepts: normalization, transactions, ACID, keys, indexing",
        role_ids=("python-developer",),
    ),
    Topic(
        id="dsa",
        name="DSA",
        description="Data structures and algorithms: arrays, linked lists, trees, sorting, time complexity",
        role_ids=("python-developer",),
    ),
    Topic(
        id="fastapi",
        name="FastAPI",
        description="FastAPI: routing, Pydantic validation, dependency injection, async, authentication",
        role_ids=("python-developer",),
    ),
]


def get_role(role_id: str) -> Role | None:
    return next((role for role in ROLES if role.id == role_id), None)


def get_topic(topic_id: str) -> Topic | None:
    return next((topic for topic in TOPICS if topic.id == topic_id), None)


def topics_for_role(role_id: str) -> list[Topic]:
    return [topic for topic in TOPICS if role_id in topic.role_ids]