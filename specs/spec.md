# Which column is which

Written on 29 December 2026. The models are reading the tables as this is pushed, and nothing has been scored on the test tables. Only the design tables have been looked at with
any of the methods: 7 of them to find a question that the 2B model understands, and all 32 for the dictionary and the checks on the cells.

A 4B model was going to read the tables too. I took it out before scoring anything, for time.

## The problem

A company signs a new customer and asks for their data: customers, products, orders, invoices. An export arrives with the headers of another system, in another language, with
forty columns of which nine matter. Before loading it, somebody decides which column is each field. If that goes wrong, nobody is told: the shipping cost goes in as the price,
and the first to notice is the customer, on an invoice.

**Question for whoever decides:** how many of those decisions can be left to a program, and how many should a person still take, if at most 2 in 100 decisions made without asking
may be wrong?

And a second one, for the month after: **the same customer sends the next file. When is it safe to load it with the mapping we saved?**

## Data

95 real tables, 1,558 columns, from a sample of GitTables (CSV files that somebody left in public repositories, CC BY 4.0). They are exports of shops, ERP, invoicing and payment systems in
several languages. Each one has at least a few columns that belong in our system.

Our system has 36 fields: customer, contact and address, product, order, amounts, supplier. Most columns of an export are none of them, and `none` is a right answer too.

I am an AI assistant and I labelled the columns, reading the header and the cells of every table before running any method. Where two answers are defensible, both count: 'amount' in a payments file
is the total whether or not the fee is in it. So I have read
the test tables, and I wrote the dictionary after that. I took out of it the headers that only those systems use (`total collected`, `model id`, `gateway`…) and left the usual names of each field, but its result has to
be read as the best a dictionary can do. Everything that can be set is set by code with the design tables.

32 tables (481 columns) are for design and 63 (1,077 columns) for the test. A system falls on one side only: the exports of Odoo, Magento, PrestaShop or Axelor are all in the
test. The corpus had replaced names, addresses and e-mails with invented ones in some columns: those cells are treated as empty, and the methods have to go by the header.

## Ways of deciding

| Way | What it does |
|---|---|
| dictionary | the usual names of each field in five languages, and what `id` or `name` mean in a table of customers, products, orders or suppliers |
| vectors | compares the header and some cells with the description of each field (multilingual-e5-small) |
| model, no questions | a local model reads the table and names the field of each column (Qwen3.5 2B, 4 bits), and everything is loaded |
| model | the same, and a person is asked when the model isn't sure |
| all together | a logistic regression weighs the dictionary, the vectors, the model and what the cells say: an e-mail has an @, a quantity is a whole number, units × price gives the total |
| all together, without the cells | the same without the last part, to know what it adds |
| all together, without the model | the dictionary, the vectors and the cells, to know if the model is needed |

A field can come from one column only. If two columns claim the same one, the surer keeps it and a person is asked about the other.

Two kinds of column are never left out without asking, however sure the regression is: e-mails, and headers as vague as "name" in a table that could be of several things.

## What happens to each column

- **loaded:** goes to a field that is right.
- **wrong:** goes to a field that isn't.
- **left out:** set aside, and rightly.
- **lost:** set aside, and it was one of our fields.
- **asked:** a person decides. We take their answer as right.

Wrong and lost are the silent errors. The measure is how many there are for each 100 columns decided without asking, and how many columns are asked.

## Decision rule

1. With the design tables, each way gets the threshold that asks least with at most 2 silent errors in 100 decided. For the combinations each table is judged by a regression that hasn't seen its system.
   The dictionary has no threshold: it asks about the words it doesn't know. Thresholds and weights are pushed before the test is scored.
2. On the test tables, a way with more than 3 silent errors in 100 decided is out.
3. Among the rest, the one that asks least wins. If a simpler one asks about the same (the interval of the difference includes zero), the simpler one wins. The order, from the simplest: dictionary, vectors,
   all together without the model, model, all together without the cells, all together.
4. If none passes, every column goes to a person with a proposal, and that is what gets reported.

The intervals take whole systems at random, 2,000 times, because the tables of a system resemble each other.

## The second file

The first half of the rows of a table is this month's file and the second half is next month's. The mapping is right, because a person has confirmed it. Then something changes, one thing at a
time, and five times for each table when the column is taken at random: nothing, a new column, a header written in another way (`OrderDate`, `order_date`), one separator too many (every header names the column on its right: one of the real tables is like that),
two columns that change places, or every amount in cents.

Four ways of reusing the mapping: by position, by header, by header if the cells still look the same (kind of content, size of the numbers, how many are empty, sums that came out right),
and the same but holding the whole file when one column has changed. The limits come from the design tables: the strictest ones that don't stop any unchanged file.

What is counted: files in which something is loaded into the wrong field, and files that stop.

**Rule:** the check that holds the whole file goes into the product if it stops at most 1 in 10 unchanged files of the test and loads wrong fewer files than reading by header.

Two halves of the same file resemble each other more than two months do, so the false stops measured here are a minimum.

## Before the test

29 December 2026, 01:15, with the design tables read by the model and the test tables still being read.

I looked at the design columns that were wrong with most confidence and changed four things: "firstname" is now the same word as "first name"; a part of the header counts as a hint ("From Email
Address" has an e-mail inside); a column of only zeros and ones isn't a stock; and the two kinds of column that are always asked about. I also added the way without the model.

With the design tables, each one judged without its system, the best ways ask about a third of the columns with 2 errors in 100 decisions, and the one without the model asks a bit less than
the one with it. The thresholds and weights are in `results/design.json`, in the same commit as this paragraph. Nothing of the test has been scored.

## The second file, second round

29 December 2026, 01:25. With the 40 test files that have enough rows, the check that holds the whole file let nothing wrong in when there was a separator too many, but it stopped 8 of the 40 files in which nothing
had changed. The limit was 1 in 10, so by the rule it doesn't go into the product. That result is in `results/second-test.json`.

I read why. Customer and product numbers grow from one month to the next, and codes mix letters and digits in any proportion: neither is a change. So now letters and digits are the same kind of thing in a code, its numbers
can grow up to thirty times, and amounts up to ten. The new limits were chosen with the 59 files already seen (19 of design and 40 of test).

The new check is measured with tables that nobody has read: all the others of the same corpus with 20 rows or more, where the dictionary knows at least four columns, one for each different set of headers. The mapping
is the one of the dictionary. Same changes and same rule: at most 1 in 10 unchanged files stopped, and fewer files loaded wrong than reading by header.
