from os.path import join
from os import makedirs
import requests


version_cache = tuple()

def get_versions_list(cache=True, lastest=False):
    """
    :params None
    :return tuple(bool, string(message), list(versions))
    从FastMirror获取所有版本列表
    """
    try:
        global version_cache
        url = "https://download.fastmirror.net/api/v3/Vanilla/release"
        data = requests.get(url).json()
        if not data["success"]:
            return (False, data["message"], {})
        if lastest:
            versions = tuple(data["data"]["builds"])[0]
            core_version = versions["core_version"]
        else:
            count = data["data"]["count"]
            url = f"https://download.fastmirror.net/api/v3/Vanilla/release?offset=0&limit={count}"
            data = requests.get(url).json()
            if not data["success"]:
                return (False, data["message"], {})
            versions = tuple(data["data"]["builds"])
            if cache:
                version_cache = versions
        return (True, data["message"], versions)
    except requests.exceptions as e:
        return (False, f"Requests error: {e}")
    except Exception as e:
        return (False, f"Error: {e}")

def download_version(version_id, file_dir):
    try:
        if not version_cache:
            get_versions_list()
        will_download_version = {}
        for version in version_cache:
            if version["core_version"] == version_id:
                will_download_version = version
                break
        if not will_download_version:
            return (False, "Unknown version (only support releases version and above 1.16.5).")
        url = f"https://download.fastmirror.net/download/Vanilla/release/{will_download_version['core_version']}"
        data = requests.get(url, stream=True)
        makedirs(file_dir, exist_ok=True)
        with open(join(file_dir, f"Vanilla-release-{will_download_version['core_version']}.jar"), "wb") as f:
            for bl in data.iter_content(chunk_size=1024):
                if bl:
                    f.write(bl)
        return (True, f"Download {will_download_version['core_version']} success")
    except requests.exceptions as e:
        return (False, f"Requests get failure: {e}")
    except Exception as e:
        return (False, f"Get failure: {e}")


if __name__ == "__main__":
    v = get_versions_list(lastest=True)[2]["core_version"]
    print(download_version(v, "./"))