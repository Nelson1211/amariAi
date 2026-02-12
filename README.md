# Data Engineering Take-Home Project Solution

## Overview

This project reads from a json file in the producer. It creates a list of items that are related to the same parent by checking the first 
4 characters of the hts no. and adds a parent id to each item except the item at indent 0. The consumers pick up each list and write the items within the list to the database. 

The database consists of the following columns: 
1. htsno TEXT
2. indent TEXT
3. description TEXT
4. superior TEXT
5. units TEXT
6. general TEXT
7. special TEXT
8. other TEXT
9. footnotes TEXT
10. quotaQuantity TEXT
11. additionalDuties TEXT
12. addiitionalDuties TEXT
13. parent_id TEXT

When we read the records from the database, we can use the parent id to find all the records that relate to a certain parent.