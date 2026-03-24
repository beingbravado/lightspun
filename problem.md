## Requirements
1. **claim_process** transforms a JSON payload representing a single claim input with multiple lines and stores it into a RDB.
   - An example input (in CSV format) - claim_1234.csv is provided. Note that the names are not consistent in capitalization.
2. **claim_process** generates a unique id per claim.
3. **claim_process** computes the “net fee” as a result per the formula below.
“net fee” = “provider fees” + “member coinsurance” + “member copay” - “Allowed fees” (note again that the names are not consistent in capitalization).
4. A downstream service, **payments**, will consume “net fee” computed by **claim_process**.
5. Implement an endpoint that returns the top 10 provider_npis by net fees generated. The endpoint should be optimized for performance, and the you should explain the data structure and algorithm used to compute the top 10 provider_npis. It would be good to have a rate limiter to this api probably 10 req/min.


[
  {
    "provider_npi": 123456,
    "D0120": {
      "provider_fee": "xyz",
      "member_fee": "abc",
      "allowed_fee": "def"
    },
    "D2140": {
      "provider_fee": "xyz",
      "member_fee": "abc",
      "allowed_fee": "def"
    }
  },
  {
    "provider_npi": 123456,
    "D0120": {
      "provider_fee": "xyz",
      "member_fee": "abc",
      "allowed_fee": "def"
    },
    "D2140": {
      "provider_fee": "xyz",
      "member_fee": "abc",
      "allowed_fee": "def"
    }
  },
  {
    "provider_npi": 67899,
    "D0120": {
      "provider_fee": "xyz",
      "member_fee": "abc",
      "allowed_fee": "def"
    },
    "D2140": {
      "provider_fee": "xyz",
      "member_fee": "abc",
      "allowed_fee": "def"
    }
  }
]


Create a GET api in python to generate the top 10 providor_npis which have the maximum net_fee. Data is already provided in a json file (data.json), read from there.  

Data format:
[
    {
    "provider_npi": 67899,
    "D0120": {
      "provider_fee": 123,
      "member_fee": 234,
      "allowed_fee": 345
    },
    "D2140": {
      "provider_fee": 123,
      "member_fee": 234,
      "allowed_fee": 345
    }
  }
]
- "D0120", "D2140" and other fields like this are individual events which will have seperate net_fee and these net fee should be added for a specific providor_npi

Pre-processing:
- iterate through all the objects in the given array and add a unique id (UUID)
- If the fields in the array are in calitalized form then make them in small letters( consider all the field names)

How to calculate the response:
- Given an array of claims as object.
- Iterate through all the objects and calculate the net_fee for the claim
- add the net fee of the claim into the hashmap of prividor_npi to net_fee
    - formula to calculate net fee: net_fee = “provider_fee” + “member_fee” - “Allowed_fees”
    - if the providor_npi is repeated then add the values of the fields in the hashmap
- return the top 10 responses with max net_fee


output format:
[
    {
        providor_npi: int,
        net_fee: int
    }
]

Create a test cases for the api with dummy data. It should include the error responses if any of the required fields is missing. 

Give me a list of all the test cases coiver and what improvements we can do in this api.