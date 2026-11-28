import requests
from bs4 import BeautifulSoup
from aiogram.utils.i18n import gettext as _
from user_agent import generate_user_agent

from data.config import REQUEST_TIMEOUT


class WeatherProviderServerError(Exception):
    """Exception for server error from the weather provider."""


class InvalidResponse(Exception):
    """Exception for invalid response from GET request to the site."""


def get_soup_by_(url: str, lang_code: str) -> BeautifulSoup:
    """For getting BeautifulSoup object by url"""
    response = _get_response_from_(url, lang_code)
    return BeautifulSoup(response.text, "lxml")


def get_fragment_soup_by_(url: str, lang_code: str) -> BeautifulSoup:
    """For getting BeautifulSoup object of the JSON fragment by url
    (lazy loaded parts of the page: {"content": "<html>"})"""
    response = _get_response_from_(url, lang_code)
    return BeautifulSoup(response.json().get("content", ""), "lxml")


def _get_response_from_(url: str, lang_code: str) -> requests.Response:
    """For sending GET request to url and getting response"""
    url = url.strip()
    headers = {"user-agent": generate_user_agent().strip()}
    cookies = {"cookie": f"needed_thing=''; default_lang={lang_code};"}

    response = _get_(url, headers, cookies)

    if response.status_code == 410:
        url = (
            url.replace("review", "weather")
            if "review" in url
            else "/".join(url.split("/")[:-1])
        )  # set url for one day
        response = _get_(url, headers, cookies)

    if response.status_code >= 500:
        raise WeatherProviderServerError(
            f"Server error from the weather provider ({response.status_code}):"
            f"\n{url=}"
        )
    elif not response.ok:
        raise InvalidResponse(
            f"Not OK server response from the site ({response.status_code}):"
            f"\n{url=}"
        )
    return response


def _get_(url: str, headers: dict, cookies: dict) -> requests.Response:
    """For sending GET request with timeout
    (a hanging site must not block the whole bot)"""
    try:
        return requests.get(
            url, headers=headers, cookies=cookies, timeout=REQUEST_TIMEOUT
        )
    except (requests.Timeout, requests.ConnectionError) as error:
        raise WeatherProviderServerError(
            f"No response from the weather provider ({error.__class__.__name__}):"
            f"\n{url=}"
        ) from error
