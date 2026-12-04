        
              

#include <stdio.h>
#include <stdlib.h>

                        
typedef struct node
{
    char elem;
    struct node *next;
} node;

             
void push(node **first, char elem)
{
    node *new = calloc(1, sizeof(node));
    if (new == NULL)
        exit(1);
    new->elem = elem;
    new->next = *first;
    *first = new;
}

                
char pop(node **first)
{
    char elem;
    node *tmp = *first;
    if (tmp == NULL)
        return '\0';
    elem = tmp->elem;
    *first = tmp->next;
    free(tmp);
    return elem;
}

                
void free_stack(node **first)
{
    node *tmp = *first, *next;
    while (tmp != NULL)
    {
        next = tmp->next;
        free(tmp);
        tmp = next;
    }
}

int main(void)
{
    char input[100000 + 1], *ptr;
    node *first = NULL;
    int count = 0;

             
    scanf("%s", input);
    ptr = input;

             
    while (*ptr != '\0')
    {
        if (first==NULL)
        {
            push(&first, *ptr);
        }
        else
        {
                           
            if (first->elem == *ptr)
            {
                push(&first, *ptr);
            }
                             
            else
            {
                pop(&first);
                count+=2;
            }
        }
        ptr++;
    }

    printf("%d", count);

    free_stack(&first);

    return 0;
}