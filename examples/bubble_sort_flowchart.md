```mermaid
graph TD

subgraph bubble_sort_Function["bubble_sort Function"]
    S1["Function: bubble_sort(sequence, reverse=False, key=None)"]
    P1_1[Create sorted_sequence as a shallow copy of the input sequence]
    D1_1{Is len sorted_sequence <= 1?}
    P1_2[Return sorted_sequence]
    L1_1[Outer Loop: For i from 0 to len sorted_sequence - 2]
    L1_2[Inner Loop: For j from 0 to len sorted_sequence - i - 2]
    P1_4[Retrieve element1 = sorted_sequence j and element2 = sorted_sequence j+1]
    P1_5[Determine comparison_val1 and comparison_val2 by applying key if provided to element1 and element2; otherwise, use element1 and element2 directly]
    D1_2{Is reverse False AND comparison_val1 > comparison_val2 OR reverse True AND comparison_val1 < comparison_val2?}
    P1_6[Swap sorted_sequence j and sorted_sequence j+1]
    P1_3[Return the sorted_sequence]
    E1_1["End bubble_sort"]

    S1 --> P1_1
    P1_1 --> D1_1
    D1_1 -- Yes --> P1_2
    D1_1 -- No --> L1_1
    P1_2 --> E1_1
    L1_1 --> L1_2
    L1_1 -- Loop Exit --> P1_3
    L1_2 --> P1_4
    L1_2 -- Loop Exit --> L1_1
    P1_4 --> P1_5
    P1_5 --> D1_2
    D1_2 -- Yes --> P1_6
    D1_2 -- No --> L1_2
    P1_6 --> L1_2
    P1_3 --> E1_1
end

subgraph bubble_sort_inplace_Function["bubble_sort_inplace Function"]
    S2["Function: bubble_sort_inplace(sequence, reverse=False, key=None)"]
    D2_1{Is len sequence <= 1?}
    P2_1[Return implicitly None]
    L2_1[Outer Loop: For i from 0 to len sequence - 2]
    L2_2[Inner Loop: For j from 0 to len sequence - i - 2]
    P2_3[Retrieve element1 = sequence j and element2 = sequence j+1]
    P2_4[Determine comparison_val1 and comparison_val2 by applying key if provided to element1 and element2; otherwise, use element1 and element2 directly]
    D2_2{Is reverse False AND comparison_val1 > comparison_val2 OR reverse True AND comparison_val1 < comparison_val2?}
    P2_5[Swap sequence j and sequence j+1 modifies original list]
    P2_2[Return implicitly None]
    E2_1["End bubble_sort_inplace"]

    S2 --> D2_1
    D2_1 -- Yes --> P2_1
    D2_1 -- No --> L2_1
    P2_1 --> E2_1
    L2_1 --> L2_2
    L2_1 -- Loop Exit --> P2_2
    L2_2 --> P2_3
    L2_2 -- Loop Exit --> L2_1
    P2_3 --> P2_4
    P2_4 --> D2_2
    D2_2 -- Yes --> P2_5
    D2_2 -- No --> L2_2
    P2_5 --> L2_2
    P2_2 --> E2_1
end

subgraph Main_Script["Main Script Execution"]
    S3["Start Script"]
    P3_1[Initialize my_list with example data e.g. 5, 2, 8, 1, 9]
    P3_2[Call bubble_sort my_list and store the result in sorted_list_copy]
    IO3_1[/Print sorted_list_copy Output of bubble_sort/]
    P3_3[Initialize my_list_inplace with example data e.g. 5, 2, 8, 1, 9]
    P3_4[Call bubble_sort_inplace my_list_inplace]
    IO3_2[/Print my_list_inplace Modified in-place list/]
    E3_1["End Script"]

    S3 --> P3_1
    P3_1 --> P3_2
    P3_2 --> IO3_1
    IO3_1 --> P3_3
    P3_3 --> P3_4
    P3_4 --> IO3_2
    IO3_2 --> E3_1
end
```