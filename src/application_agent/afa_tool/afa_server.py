
import json
import requests
from fastmcp import FastMCP

from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__, True, 'debug')


def job_search_agentur_fuer_arbeit(what: str, where: str, area: str = "50", maximum_results: str = "100") -> str:
    """search for jobs. params can be found here: https://jobsuche.api.bund.dev/
    Args:
        what (str): Job title or keywords to search for.
        where (str): Location to search for jobs.
        area (str, optional): Search radius in kilometers. Defaults to "50".
        maximum_results (str, optional): Maximum number of results to return. Defaults to "100".
    """
    params = (
        ('angebotsart', '1'),  
        ('page', '1'),
        ('pav', 'false'),
        ('size', maximum_results),
        ('umkreis', area),
        ('was', what),
        ('wo', where),
    )
    log_this(f"Searching jobs with params: {params}", 'info')
    """
    Parameter: was (Optional)

        Freitextsuche Jobtitel (z.B. Referatsleiter).

        Parameter: wo (Optional)

        Freitextsuche Beschäftigungsort (z.B. Berlin).

        Parameter: berufsfeld (Optional)

        Freitextsuche Berufssfeld (z.B. Informatik).

        Parameter: page (Optional)

        Seite (beginnend mit 1).

        Parameter: arbeitgeber (Optional)

        ID des Arbeitgebers. z.B. "Deutsche%20Bahn%20AG"

        Parameter: zeitarbeit (Optional)

        Gibt an, ob Jobs von Zeitarbeitsfirmen in die Suchergebnisse einbezogen werden sollen (default true).

        Parameter: size (Optional)

        Anzahl der Ergebnisse

        Parameter: veroeffentlichtseit (Optional)

        Anzahl der Tage, seit der Job veröffentlicht wurde. Kann zwischen 0 und 100 Tagen liegen.

        Parameter: pav (Optional)

        false
        true
        Private Arbeitsvermittlung: Gibt an, ob Jobs von privaten Arbeitsvermittlungen in die Suchergebnisse einbezogen werden sollen.

        Parameter: angebotsart (Optional)

        1
        2
        4
        34
        Angebotsart: 1=ARBEIT; 2=SELBSTAENDIGKEIT; 4=AUSBILDUNG/Duales Studium; 34=Praktikum/Trainee.

        Parameter: befristung (Optional)

        1
        2
        Befristung: 1 = befristet; 2 = unbefristet. Mehrere Semikolon-separierte Werte möglich (z.B. befristung=1;2).

        Parameter: behinderung (Optional)

        false
        true
        Parameter: corona (Optional)

        false
        true
        Corona: Es werden nur Jobs die im Kontext von Corona angeboten werden angezeigt wenn true.

        Parameter: umkreis (Optional)

        Umkreis: in Kilometern von Wo-Parameter (z.B. 25 oder 200).

        Parameter: arbeitszeit (Optional)

        vz
        tz
        snw
        ho
        mj
        Arbeitszeit: vz=VOLLZEIT, tz=TEILZEIT, snw=SCHICHT_NACHTARBEIT_WOCHENENDE, ho=HEIM_TELEARBEIT, mj=MINIJOB. Mehrere Semikolon-separierte Werte möglich (z.B. arbeitszeit=vz;tz). 
    """
    headers = {
        "User-Agent": "Jobsuche/2.9.2 (de.arbeitsagentur.jobboerse; build:1077; iOS 15.1.0) Alamofire/5.4.4",
        "Host": "rest.arbeitsagentur.de",
        "X-API-Key": "jobboerse-jobsuche",
        "Connection": "keep-alive",
    }
    response = requests.get(
        "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/app/jobs",
        headers=headers,
        params=params,
        verify=False,
    )
    log_this(f"Job search API response: {response}", 'debug')
    data_dict = response.json()
    log_this(f"Job search API response: {data_dict}", 'debug')
    with open("response.json", "w") as f:
        json.dump(data_dict, f, indent=4)
    return json.dumps(data_dict.get("stellenangebote", []))


def register_job_search_tool(mpc: FastMCP) -> None:
    """
    Register the job search tool with the FastMCP instance.
    Args:
        mpc (FastMCP): The FastMCP instance to register the tool with.
    """
    @mpc.tool()
    async def arbeitsagentur_job_search(
        what: str,
        where: str,
        area: str = "50",
        maximum_results: str = "100",
    ) -> str:
        """
        Search for jobs using the Arbeitsagentur API.
        """
        return job_search_agentur_fuer_arbeit(what, where, area, maximum_results)



def create_job_search_server() -> FastMCP:
    """
    Create and return a FastMCP job search server instance.
    Returns:
        FastMCP: The configured FastMCP instance.
    """
    mpc = FastMCP("job_search")
    register_job_search_tool(mpc)
    return mpc