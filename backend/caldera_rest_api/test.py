"""
POST /api/v2/adversaries HTTP/1.1

Host: localhost:8888
User-Agent: Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:135.0) Gecko/20100101 Firefox/135.0
Accept: application/json, text/plain, */*
Accept-Language: en-US,en;q=0.5
Accept-Encoding: gzip, deflate, br
Content-Type: application/json
Content-Length: 311
Origin: http://localhost:8888
Connection: keep-alive
Referer: http://localhost:8888/adversaries
Cookie: API_SESSION="gAAAAABooqWcioRFO37_dOtrci0GTlnu-womMiV9oXN65OfZ0sPpqczndL8tATzVXzngichsR6QOa7vRl5klPH9MhcfrWUMt9Q2JNENrjjcTBvuBgJG6Mr2resRI4VsmAybw2fOD7gCSxUIjHq713pY_PSOJsl9FIQ=="
Sec-Fetch-Dest: empty
Sec-Fetch-Mode: cors
Sec-Fetch-Site: same-origin
Priority: u=0

{
    "name":"CTI-Scenario-3",
    "description":"|",
    "atomic_ordering": [
        "1afaec09315ab71fdfb167175e8a019a",
        "e5f9de8f-3df1-4e78-ad92-a784e3f6770d",
        "4150ef18184112953ae5742a3f8de64e",
        "ff77db3d-ded1-48da-9885-8dfc097edec0",
        "90cbd004-d5e9-4b05-9abe-12b93f77ede3",
        "82304a248a0378a553b9f6674126dba6"
]}
"""


"""
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Content-Length: 581
Date: Mon, 18 Aug 2025 04:05:08 GMT
Server: Python/3.12 aiohttp/3.10.11

{
    "adversary_id": "06c26ed3-83d4-4eaf-a5bd-4ab2bd3ba952", 
    "name": "CTI-Scenario-3", 
    "description": "A short campaign where a spearphishing attachment delivers PowerShell code that immediately creates a scheduled task,", 
    "atomic_ordering": [
        "1afaec09315ab71fdfb167175e8a019a", 
        "e5f9de8f-3df1-4e78-ad92-a784e3f6770d", 
        "4150ef18184112953ae5742a3f8de64e", 
        "ff77db3d-ded1-48da-9885-8dfc097edec0", 
        "90cbd004-d5e9-4b05-9abe-12b93f77ede3", 
        "82304a248a0378a553b9f6674126dba6"
    ], 
    "objective": "495a9828-cab1-44dd-a0ca-66e58177d8cc", 
    "tags": [], 
    "has_repeatable_abilities": false, 
    "plugin": ""
}
"""

"""
POST /api/v2/operations HTTP/1.1
Host: localhost:8888
User-Agent: Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:135.0) Gecko/20100101 Firefox/135.0
Accept: application/json, text/plain, */*
Accept-Language: en-US,en;q=0.5
Accept-Encoding: gzip, deflate, br
Content-Type: application/json
Content-Length: 341
Origin: http://localhost:8888
Connection: keep-alive
Referer: http://localhost:8888/operations
Cookie: API_SESSION="gAAAAABooqWcioRFO37_dOtrci0GTlnu-womMiV9oXN65OfZ0sPpqczndL8tATzVXzngichsR6QOa7vRl5klPH9MhcfrWUMt9Q2JNENrjjcTBvuBgJG6Mr2resRI4VsmAybw2fOD7gCSxUIjHq713pY_PSOJsl9FIQ=="
Sec-Fetch-Dest: empty
Sec-Fetch-Mode: cors
Sec-Fetch-Site: same-origin
Priority: u=0

{
    "name":"new",
    "autonomous":1,
    "use_learning_parsers":true,
    "auto_close":false,
    "jitter":"2/8",
    "state":"running",
    "visibility":51,
    "obfuscator":"plain-text",
    "source": {
        "id":"ed32b9c3-9593-4c33-b0db-e2007315096b"
    },
    "planner": {
        "id":"aaa7c857-37a0-4c4a-85f7-4e9f7f30e31a"
    },
    "adversary": {
        "adversary_id":"06c26ed3-83d4-4eaf-a5bd-4ab2bd3ba952"
    },
    "group":""
}
"""

"""
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Content-Length: 3718
Date: Mon, 18 Aug 2025 04:05:34 GMT
Server: Python/3.12 aiohttp/3.10.11

{
    "id": "ca6cf725-6606-4ebf-a946-0fe8f0d7d07f",
    "name": "new",
    "host_group": [],
    "adversary": {
        "adversary_id": "06c26ed3-83d4-4eaf-a5bd-4ab2bd3ba952",
        "name": "CTI-Scenario-3",
        "description": "A short campaign where a spearphishing attachment delivers PowerShell code that immediately creates a scheduled task,",
        "atomic_ordering": [
            "1afaec09315ab71fdfb167175e8a019a",
            "e5f9de8f-3df1-4e78-ad92-a784e3f6770d",
            "4150ef18184112953ae5742a3f8de64e",
            "ff77db3d-ded1-48da-9885-8dfc097edec0",
            "90cbd004-d5e9-4b05-9abe-12b93f77ede3",
            "82304a248a0378a553b9f6674126dba6"
        ],
        "objective": "495a9828-cab1-44dd-a0ca-66e58177d8cc",
        "tags": [],
        "has_repeatable_abilities": false,
        "plugin": ""
    },
    "jitter": "2/8",
    "planner": {
        "id": "aaa7c857-37a0-4c4a-85f7-4e9f7f30e31a",
        "name": "atomic",
        "module": "app.planners.atomic",
        "params": {},
        "description": "During each phase of the operation, the atomic planner iterates through each agent and sends the next\navailable ability it thinks that agent can complete. This decision is based on the agent matching the operating\nsystem (execution platform) of the ability and the ability command having no unsatisfied variables.\nThe planner then waits for each agent to complete its command before determining the subsequent abilities.\nThe abilities are processed in the order set by each agent's atomic ordering.\nFor instance, if agent A has atomic ordering (A1, A2, A3) and agent B has atomic ordering (B1, B2, B3), then\nthe planner would send (A1, B1) in the first phase, then (A2, B2), etc.\n",
        "stopping_conditions": [],
        "ignore_enforcement_modules": [],
        "allow_repeatable_abilities": false,
        "plugin": ""
    },
    "start": "2025-08-18T04:05:34Z",
    "state": "running",
    "obfuscator": "plain-text",
    "autonomous": 1,
    "chain": [],
    "auto_close": false,
    "visibility": 51,
    "objective": "",
    "use_learning_parsers": true,
    "group": "",
    "source": {
        "id": "ed32b9c3-9593-4c33-b0db-e2007315096b",
        "name": "basic",
        "facts": [
            {
                "unique": "file.sensitive.extensionwav",
                "trait": "file.sensitive.extension",
                "name": "file.sensitive.extension",
                "value": "wav",
                "created": "2025-08-18T04:05:34Z",
                "score": 1,
                "source": "ed32b9c3-9593-4c33-b0db-e2007315096b",
                "origin_type": "IMPORTED",
                "links": [],
                "relationships": [],
                "limit_count": -1,
                "collected_by": [],
                "technique_id": null
            },
            {
                "unique": "file.sensitive.extensionyml",
                "trait": "file.sensitive.extension",
                "name": "file.sensitive.extension",
                "value": "yml",
                "created": "2025-08-18T04:05:34Z",
                "score": 1,
                "source": "ed32b9c3-9593-4c33-b0db-e2007315096b",
                "origin_type": "IMPORTED",
                "links": [],
                "relationships": [],
                "limit_count": -1,
                "collected_by": [],
                "technique_id": null
            },
            {
                "unique": "file.sensitive.extensionpng",
                "trait": "file.sensitive.extension",
                "name": "file.sensitive.extension",
                "value": "png",
                "created": "2025-08-18T04:05:34Z",
                "score": 1,
                "source": "ed32b9c3-9593-4c33-b0db-e2007315096b",
                "origin_type": "IMPORTED",
                "links": [],
                "relationships": [],
                "limit_count": -1,
                "collected_by": [],
                "technique_id": null
            },
            {
                "unique": "server.malicious.urlkeyloggedsite.com",
                "trait": "server.malicious.url",
                "name": "server.malicious.url",
                "value": "keyloggedsite.com",
                "created": "2025-08-18T04:05:34Z",
                "score": 1,
                "source": "ed32b9c3-9593-4c33-b0db-e2007315096b",
                "origin_type": "IMPORTED",
                "links": [],
                "relationships": [],
                "limit_count": -1,
                "collected_by": [],
                "technique_id": null
            }
        ],
        "rules": [
            {
                "action": "DENY",
                "trait": "file.sensitive.extension",
                "match": ".*"
            },
            {
                "action": "ALLOW",
                "trait": "file.sensitive.extension",
                "match": "png"
            },
            {
                "action": "ALLOW",
                "trait": "file.sensitive.extension",
                "match": "yml"
            },
            {
                "action": "ALLOW",
                "trait": "file.sensitive.extension",
                "match": "wav"
            }
        ],
        "adjustments": [],
        "relationships": [],
        "plugin": "stockpile"
    }
}
"""