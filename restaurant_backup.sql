--
-- PostgreSQL database dump
--

\restrict htWdaktrVm9yn3TO99andksUqYFDriiSPBEjMwjrbBacbS0S0NwqvvYKdTtAiHh

-- Dumped from database version 18.3
-- Dumped by pg_dump version 18.3

-- Started on 2026-10-06 15:41:08

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 230 (class 1259 OID 25386)
-- Name: customers; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.customers (
    customer_id integer NOT NULL,
    name character varying(100) NOT NULL,
    phone character varying(20),
    email character varying(100)
);


ALTER TABLE public.customers OWNER TO postgres;

--
-- TOC entry 229 (class 1259 OID 25385)
-- Name: customers_customer_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.customers_customer_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.customers_customer_id_seq OWNER TO postgres;

--
-- TOC entry 5115 (class 0 OID 0)
-- Dependencies: 229
-- Name: customers_customer_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.customers_customer_id_seq OWNED BY public.customers.customer_id;


--
-- TOC entry 224 (class 1259 OID 25353)
-- Name: ingredients; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.ingredients (
    ingredient_id integer NOT NULL,
    name character varying(100) NOT NULL,
    quantity numeric(10,2) DEFAULT 0,
    unit character varying(20)
);


ALTER TABLE public.ingredients OWNER TO postgres;

--
-- TOC entry 223 (class 1259 OID 25352)
-- Name: ingredients_ingredient_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.ingredients_ingredient_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ingredients_ingredient_id_seq OWNER TO postgres;

--
-- TOC entry 5116 (class 0 OID 0)
-- Dependencies: 223
-- Name: ingredients_ingredient_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.ingredients_ingredient_id_seq OWNED BY public.ingredients.ingredient_id;


--
-- TOC entry 226 (class 1259 OID 25363)
-- Name: menu; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.menu (
    food_id integer NOT NULL,
    food_name character varying(100) NOT NULL,
    price numeric(10,2) NOT NULL,
    description text
);


ALTER TABLE public.menu OWNER TO postgres;

--
-- TOC entry 225 (class 1259 OID 25362)
-- Name: menu_food_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.menu_food_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.menu_food_id_seq OWNER TO postgres;

--
-- TOC entry 5117 (class 0 OID 0)
-- Dependencies: 225
-- Name: menu_food_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.menu_food_id_seq OWNED BY public.menu.food_id;


--
-- TOC entry 237 (class 1259 OID 25456)
-- Name: menu_ingredients; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.menu_ingredients (
    food_id integer NOT NULL,
    ingredient_id integer NOT NULL,
    quantity numeric(10,2) NOT NULL
);


ALTER TABLE public.menu_ingredients OWNER TO postgres;

--
-- TOC entry 234 (class 1259 OID 25418)
-- Name: order_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.order_items (
    order_item_id integer NOT NULL,
    order_id integer NOT NULL,
    food_id integer NOT NULL,
    quantity integer NOT NULL,
    price numeric(10,2) NOT NULL
);


ALTER TABLE public.order_items OWNER TO postgres;

--
-- TOC entry 233 (class 1259 OID 25417)
-- Name: order_items_order_item_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.order_items_order_item_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.order_items_order_item_id_seq OWNER TO postgres;

--
-- TOC entry 5118 (class 0 OID 0)
-- Dependencies: 233
-- Name: order_items_order_item_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.order_items_order_item_id_seq OWNED BY public.order_items.order_item_id;


--
-- TOC entry 232 (class 1259 OID 25395)
-- Name: orders; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.orders (
    order_id integer NOT NULL,
    customer_id integer NOT NULL,
    staff_id integer NOT NULL,
    "time" timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    status character varying(30) DEFAULT 'Pending'::character varying,
    total_amount numeric(10,2) DEFAULT 0
);


ALTER TABLE public.orders OWNER TO postgres;

--
-- TOC entry 231 (class 1259 OID 25394)
-- Name: orders_order_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.orders_order_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.orders_order_id_seq OWNER TO postgres;

--
-- TOC entry 5119 (class 0 OID 0)
-- Dependencies: 231
-- Name: orders_order_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.orders_order_id_seq OWNED BY public.orders.order_id;


--
-- TOC entry 236 (class 1259 OID 25440)
-- Name: payments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payments (
    payment_id integer NOT NULL,
    order_id integer NOT NULL,
    amount numeric(10,2) NOT NULL,
    payment_method character varying(30),
    status character varying(30) DEFAULT 'Pending'::character varying,
    payment_time timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


ALTER TABLE public.payments OWNER TO postgres;

--
-- TOC entry 235 (class 1259 OID 25439)
-- Name: payments_payment_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.payments_payment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.payments_payment_id_seq OWNER TO postgres;

--
-- TOC entry 5120 (class 0 OID 0)
-- Dependencies: 235
-- Name: payments_payment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.payments_payment_id_seq OWNED BY public.payments.payment_id;


--
-- TOC entry 222 (class 1259 OID 25337)
-- Name: products; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.products (
    product_id integer NOT NULL,
    product_name character varying(100) NOT NULL,
    price numeric(10,2) NOT NULL,
    quantity integer DEFAULT 0,
    supplier_id integer
);


ALTER TABLE public.products OWNER TO postgres;

--
-- TOC entry 221 (class 1259 OID 25336)
-- Name: products_product_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.products_product_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.products_product_id_seq OWNER TO postgres;

--
-- TOC entry 5121 (class 0 OID 0)
-- Dependencies: 221
-- Name: products_product_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.products_product_id_seq OWNED BY public.products.product_id;


--
-- TOC entry 228 (class 1259 OID 25375)
-- Name: staff; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.staff (
    staff_id integer NOT NULL,
    name character varying(100) NOT NULL,
    "position" character varying(50) NOT NULL,
    salary numeric(10,2) NOT NULL
);


ALTER TABLE public.staff OWNER TO postgres;

--
-- TOC entry 227 (class 1259 OID 25374)
-- Name: staff_staff_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.staff_staff_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.staff_staff_id_seq OWNER TO postgres;

--
-- TOC entry 5122 (class 0 OID 0)
-- Dependencies: 227
-- Name: staff_staff_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.staff_staff_id_seq OWNED BY public.staff.staff_id;


--
-- TOC entry 220 (class 1259 OID 25328)
-- Name: suppliers; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.suppliers (
    supplier_id integer NOT NULL,
    name character varying(100) NOT NULL,
    phone character varying(20),
    address character varying(200)
);


ALTER TABLE public.suppliers OWNER TO postgres;

--
-- TOC entry 219 (class 1259 OID 25327)
-- Name: suppliers_supplier_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.suppliers_supplier_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.suppliers_supplier_id_seq OWNER TO postgres;

--
-- TOC entry 5123 (class 0 OID 0)
-- Dependencies: 219
-- Name: suppliers_supplier_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.suppliers_supplier_id_seq OWNED BY public.suppliers.supplier_id;


--
-- TOC entry 4907 (class 2604 OID 25389)
-- Name: customers customer_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.customers ALTER COLUMN customer_id SET DEFAULT nextval('public.customers_customer_id_seq'::regclass);


--
-- TOC entry 4903 (class 2604 OID 25356)
-- Name: ingredients ingredient_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.ingredients ALTER COLUMN ingredient_id SET DEFAULT nextval('public.ingredients_ingredient_id_seq'::regclass);


--
-- TOC entry 4905 (class 2604 OID 25366)
-- Name: menu food_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.menu ALTER COLUMN food_id SET DEFAULT nextval('public.menu_food_id_seq'::regclass);


--
-- TOC entry 4912 (class 2604 OID 25421)
-- Name: order_items order_item_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items ALTER COLUMN order_item_id SET DEFAULT nextval('public.order_items_order_item_id_seq'::regclass);


--
-- TOC entry 4908 (class 2604 OID 25398)
-- Name: orders order_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.orders ALTER COLUMN order_id SET DEFAULT nextval('public.orders_order_id_seq'::regclass);


--
-- TOC entry 4913 (class 2604 OID 25443)
-- Name: payments payment_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payments ALTER COLUMN payment_id SET DEFAULT nextval('public.payments_payment_id_seq'::regclass);


--
-- TOC entry 4901 (class 2604 OID 25340)
-- Name: products product_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.products ALTER COLUMN product_id SET DEFAULT nextval('public.products_product_id_seq'::regclass);


--
-- TOC entry 4906 (class 2604 OID 25378)
-- Name: staff staff_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.staff ALTER COLUMN staff_id SET DEFAULT nextval('public.staff_staff_id_seq'::regclass);


--
-- TOC entry 4900 (class 2604 OID 25331)
-- Name: suppliers supplier_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers ALTER COLUMN supplier_id SET DEFAULT nextval('public.suppliers_supplier_id_seq'::regclass);


--
-- TOC entry 5102 (class 0 OID 25386)
-- Dependencies: 230
-- Data for Name: customers; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.customers (customer_id, name, phone, email) FROM stdin;
1	Alex	+77071111111	aset@gmail.com
2	John	+77072222222	john@gmail.com
3	Alex	+77073333333	alex@gmail.com
4	Daniel	+77074444444	daniel@gmail.com
5	Mike	+77075555555	mike@gmail.com
6	David	+77076666666	david@gmail.com
7	James	+77077777777	james@gmail.com
8	Robert	+77078888888	robert@gmail.com
9	William	+77079999999	william@gmail.com
10	Thomas	+77070000000	thomas@gmail.com
11	Marin	+77777554488	mailmail@mail.ru
12	Dick	+77788895566	postpost@gmail.com
13	Dick	+77788895566	postpost@gmail.com
14	Brian	+77777445512	brian@gmail.com
15	Brian	+77777445512	brian@gmail.com
16	Mia	+77745421548	pochta@gmail.com
17	aset	+77777618821	aseeeeeeet@gmail.com
18	aset	+77777618821	aseeeeeeet@gmail.com
19	Aset	+13024148567	brian@gmail.com
\.


--
-- TOC entry 5096 (class 0 OID 25353)
-- Dependencies: 224
-- Data for Name: ingredients; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.ingredients (ingredient_id, name, quantity, unit) FROM stdin;
1	Beef	25.00	kg
2	Chicken	30.00	kg
3	Cheese	20.00	kg
4	Tomato	40.00	kg
5	Potato	50.00	kg
6	Onion	35.00	kg
7	Bread	30.00	pcs
8	Rice	40.00	kg
9	Pasta	25.00	kg
10	Mushroom	20.00	kg
11	Lettuce	25.00	kg
12	Egg	50.00	pcs
13	Milk	30.00	L
14	Cream	20.00	L
15	Chocolate	15.00	kg
16	Apple	30.00	kg
17	Orange	30.00	kg
18	Coffee Beans	10.00	kg
19	Tea	15.00	kg
20	Cola	50.00	L
\.


--
-- TOC entry 5098 (class 0 OID 25363)
-- Dependencies: 226
-- Data for Name: menu; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.menu (food_id, food_name, price, description) FROM stdin;
1	Beef Burger	3500.00	Beef, cheese, tomato and lettuce
2	Chicken Burger	3200.00	Chicken, cheese, tomato and lettuce
3	Cheese Pizza	4200.00	Pizza with tomato sauce and cheese
4	Beef Pizza	4800.00	Pizza with beef, tomato and cheese
5	Chicken Pasta	3800.00	Pasta with chicken and cream
6	Mushroom Pasta	3500.00	Pasta with mushrooms and cream
7	Fried Chicken	3600.00	Crispy fried chicken
8	French Fries	1500.00	Crispy potato fries
9	Beef Rice	4000.00	Rice with beef and vegetables
10	Chicken Rice	3700.00	Rice with chicken and vegetables
11	Caesar Salad	3000.00	Chicken, lettuce, cheese and tomato
12	Vegetable Salad	2200.00	Fresh tomato, lettuce and onion
13	Mushroom Soup	2500.00	Cream soup with mushrooms
14	Chicken Soup	2700.00	Chicken soup with vegetables
15	Chocolate Cake	2200.00	Chocolate cake with cream
16	Apple Pie	2000.00	Apple pie with cream
17	Coffee	1200.00	Freshly brewed coffee
18	Tea	900.00	Black tea
19	Orange Juice	1500.00	Fresh orange juice
20	Cola	800.00	Cold soft drink
\.


--
-- TOC entry 5109 (class 0 OID 25456)
-- Dependencies: 237
-- Data for Name: menu_ingredients; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.menu_ingredients (food_id, ingredient_id, quantity) FROM stdin;
1	1	0.15
1	7	1.00
1	3	0.05
1	4	0.05
1	11	0.03
2	2	0.15
2	7	1.00
2	3	0.05
2	4	0.05
2	11	0.03
3	3	0.15
3	4	0.10
4	1	0.15
4	3	0.15
4	4	0.10
5	2	0.15
5	9	0.15
5	14	0.10
6	9	0.15
6	10	0.10
6	14	0.10
7	2	0.20
7	12	1.00
8	5	0.25
9	1	0.15
9	8	0.15
9	6	0.05
10	2	0.15
10	8	0.15
10	6	0.05
11	2	0.10
11	11	0.10
11	3	0.05
11	4	0.05
12	11	0.10
12	4	0.10
12	6	0.05
13	10	0.10
13	14	0.10
14	2	0.10
14	4	0.05
14	6	0.05
15	15	0.10
15	13	0.10
15	12	1.00
16	16	0.15
16	13	0.10
17	18	0.02
17	13	0.10
18	19	0.01
19	17	0.20
20	20	0.30
\.


--
-- TOC entry 5106 (class 0 OID 25418)
-- Dependencies: 234
-- Data for Name: order_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.order_items (order_item_id, order_id, food_id, quantity, price) FROM stdin;
1	1	1	1	3500.00
2	1	8	1	1500.00
3	1	18	1	900.00
4	2	2	1	3200.00
5	2	20	1	800.00
6	2	18	1	900.00
7	3	3	1	4200.00
8	4	4	1	4800.00
9	4	17	1	1200.00
10	4	18	1	900.00
11	5	5	1	3800.00
12	6	9	1	4000.00
13	6	20	1	800.00
14	6	18	1	900.00
15	7	1	2	3500.00
16	7	8	1	1500.00
17	8	10	1	3700.00
18	9	11	1	3000.00
19	9	17	1	1200.00
20	9	18	1	900.00
21	10	15	1	2200.00
22	10	19	1	1500.00
23	10	18	1	900.00
24	11	1	1	3500.00
25	11	2	1	3200.00
26	12	1	1	3500.00
27	12	2	1	3200.00
28	12	3	1	4200.00
29	14	2	1	3200.00
30	14	3	1	4200.00
31	15	1	1	3500.00
32	17	1	3	3500.00
33	17	2	1	3200.00
\.


--
-- TOC entry 5104 (class 0 OID 25395)
-- Dependencies: 232
-- Data for Name: orders; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.orders (order_id, customer_id, staff_id, "time", status, total_amount) FROM stdin;
1	1	1	2026-09-15 12:30:00	Completed	5800.00
2	2	2	2026-09-15 13:10:00	Completed	5000.00
3	3	3	2026-09-15 14:20:00	Pending	4200.00
4	4	1	2026-09-15 15:00:00	Completed	7000.00
5	5	4	2026-09-15 16:15:00	Preparing	3800.00
6	6	5	2026-09-15 17:30:00	Completed	6400.00
7	7	2	2026-09-15 18:00:00	Pending	8000.00
8	8	3	2026-09-15 18:40:00	Completed	3700.00
9	9	4	2026-09-15 19:20:00	Preparing	5700.00
10	10	5	2026-09-15 20:00:00	Completed	4400.00
11	13	1	2026-09-15 14:05:35.875236	Pending	6700.00
12	14	1	2026-09-15 14:06:55.357747	Pending	10900.00
13	15	1	2026-09-15 14:10:42.207881	Pending	0.00
14	16	1	2026-09-15 15:02:48.556334	Pending	7400.00
15	17	1	2026-09-30 09:58:19.241688	Pending	3500.00
16	18	1	2026-09-30 10:01:21.198935	Pending	0.00
17	19	1	2026-10-06 15:20:25.703842	Pending	13700.00
\.


--
-- TOC entry 5108 (class 0 OID 25440)
-- Dependencies: 236
-- Data for Name: payments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payments (payment_id, order_id, amount, payment_method, status, payment_time) FROM stdin;
1	1	5800.00	Card	Paid	2026-09-15 12:35:00
2	2	5000.00	Cash	Paid	2026-09-15 13:15:00
3	3	4200.00	Card	Pending	2026-09-15 14:25:00
4	4	7000.00	Card	Paid	2026-09-15 15:05:00
5	5	3800.00	Cash	Pending	2026-09-15 16:20:00
6	6	6400.00	Card	Paid	2026-09-15 17:35:00
7	7	8000.00	Card	Pending	2026-09-15 18:05:00
8	8	3700.00	Cash	Paid	2026-09-15 18:45:00
9	9	5700.00	Card	Pending	2026-09-15 19:25:00
10	10	4400.00	Cash	Paid	2026-09-15 20:05:00
\.


--
-- TOC entry 5094 (class 0 OID 25337)
-- Dependencies: 222
-- Data for Name: products; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.products (product_id, product_name, price, quantity, supplier_id) FROM stdin;
1	Beef	3500.00	25	1
2	Chicken	2200.00	30	1
3	Cheese	2800.00	20	2
4	Tomato	900.00	40	4
5	Potato	700.00	50	4
6	Onion	500.00	35	4
7	Bread	600.00	30	2
8	Rice	800.00	40	3
9	Pasta	900.00	25	3
10	Mushroom	1500.00	20	4
11	Lettuce	700.00	25	4
12	Egg	600.00	50	2
13	Milk	800.00	30	2
14	Cream	1200.00	20	2
15	Chocolate	1800.00	15	2
16	Apple	700.00	30	4
17	Orange	800.00	30	4
18	Coffee Beans	4500.00	10	5
19	Tea	1800.00	15	5
20	Cola	500.00	50	5
\.


--
-- TOC entry 5100 (class 0 OID 25375)
-- Dependencies: 228
-- Data for Name: staff; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.staff (staff_id, name, "position", salary) FROM stdin;
1	John	Waiter	180000.00
2	Mike	Waiter	185000.00
3	Chris	Waiter	190000.00
4	Daniel	Waiter	180000.00
5	David	Waiter	195000.00
6	Robert	Cook	250000.00
7	William	Cook	260000.00
8	Thomas	Cook	255000.00
9	Andrew	Manager	350000.00
10	James	Cashier	200000.00
\.


--
-- TOC entry 5092 (class 0 OID 25328)
-- Dependencies: 220
-- Data for Name: suppliers; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.suppliers (supplier_id, name, phone, address) FROM stdin;
1	Fresh Food	+77010000001	Almaty
2	Food Market	+77010000002	Almaty
3	Daily Supply	+77010000003	Almaty
4	Green Farm	+77010000004	Almaty
5	Drink House	+77010000005	Almaty
\.


--
-- TOC entry 5124 (class 0 OID 0)
-- Dependencies: 229
-- Name: customers_customer_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.customers_customer_id_seq', 19, true);


--
-- TOC entry 5125 (class 0 OID 0)
-- Dependencies: 223
-- Name: ingredients_ingredient_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.ingredients_ingredient_id_seq', 20, true);


--
-- TOC entry 5126 (class 0 OID 0)
-- Dependencies: 225
-- Name: menu_food_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.menu_food_id_seq', 20, true);


--
-- TOC entry 5127 (class 0 OID 0)
-- Dependencies: 233
-- Name: order_items_order_item_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.order_items_order_item_id_seq', 33, true);


--
-- TOC entry 5128 (class 0 OID 0)
-- Dependencies: 231
-- Name: orders_order_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.orders_order_id_seq', 17, true);


--
-- TOC entry 5129 (class 0 OID 0)
-- Dependencies: 235
-- Name: payments_payment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.payments_payment_id_seq', 10, true);


--
-- TOC entry 5130 (class 0 OID 0)
-- Dependencies: 221
-- Name: products_product_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.products_product_id_seq', 20, true);


--
-- TOC entry 5131 (class 0 OID 0)
-- Dependencies: 227
-- Name: staff_staff_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.staff_staff_id_seq', 10, true);


--
-- TOC entry 5132 (class 0 OID 0)
-- Dependencies: 219
-- Name: suppliers_supplier_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.suppliers_supplier_id_seq', 5, true);


--
-- TOC entry 4927 (class 2606 OID 25393)
-- Name: customers customers_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (customer_id);


--
-- TOC entry 4921 (class 2606 OID 25361)
-- Name: ingredients ingredients_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.ingredients
    ADD CONSTRAINT ingredients_pkey PRIMARY KEY (ingredient_id);


--
-- TOC entry 4935 (class 2606 OID 25463)
-- Name: menu_ingredients menu_ingredients_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.menu_ingredients
    ADD CONSTRAINT menu_ingredients_pkey PRIMARY KEY (food_id, ingredient_id);


--
-- TOC entry 4923 (class 2606 OID 25373)
-- Name: menu menu_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.menu
    ADD CONSTRAINT menu_pkey PRIMARY KEY (food_id);


--
-- TOC entry 4931 (class 2606 OID 25428)
-- Name: order_items order_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_pkey PRIMARY KEY (order_item_id);


--
-- TOC entry 4929 (class 2606 OID 25406)
-- Name: orders orders_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_pkey PRIMARY KEY (order_id);


--
-- TOC entry 4933 (class 2606 OID 25450)
-- Name: payments payments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_pkey PRIMARY KEY (payment_id);


--
-- TOC entry 4919 (class 2606 OID 25346)
-- Name: products products_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (product_id);


--
-- TOC entry 4925 (class 2606 OID 25384)
-- Name: staff staff_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.staff
    ADD CONSTRAINT staff_pkey PRIMARY KEY (staff_id);


--
-- TOC entry 4917 (class 2606 OID 25335)
-- Name: suppliers suppliers_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers
    ADD CONSTRAINT suppliers_pkey PRIMARY KEY (supplier_id);


--
-- TOC entry 4942 (class 2606 OID 25464)
-- Name: menu_ingredients menu_ingredients_food_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.menu_ingredients
    ADD CONSTRAINT menu_ingredients_food_id_fkey FOREIGN KEY (food_id) REFERENCES public.menu(food_id);


--
-- TOC entry 4943 (class 2606 OID 25469)
-- Name: menu_ingredients menu_ingredients_ingredient_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.menu_ingredients
    ADD CONSTRAINT menu_ingredients_ingredient_id_fkey FOREIGN KEY (ingredient_id) REFERENCES public.ingredients(ingredient_id);


--
-- TOC entry 4939 (class 2606 OID 25434)
-- Name: order_items order_items_food_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_food_id_fkey FOREIGN KEY (food_id) REFERENCES public.menu(food_id);


--
-- TOC entry 4940 (class 2606 OID 25429)
-- Name: order_items order_items_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.orders(order_id);


--
-- TOC entry 4937 (class 2606 OID 25407)
-- Name: orders orders_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(customer_id);


--
-- TOC entry 4938 (class 2606 OID 25412)
-- Name: orders orders_staff_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_staff_id_fkey FOREIGN KEY (staff_id) REFERENCES public.staff(staff_id);


--
-- TOC entry 4941 (class 2606 OID 25451)
-- Name: payments payments_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.orders(order_id);


--
-- TOC entry 4936 (class 2606 OID 25347)
-- Name: products products_supplier_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_supplier_id_fkey FOREIGN KEY (supplier_id) REFERENCES public.suppliers(supplier_id);


-- Completed on 2026-10-06 15:41:08

--
-- PostgreSQL database dump complete
--

\unrestrict htWdaktrVm9yn3TO99andksUqYFDriiSPBEjMwjrbBacbS0S0NwqvvYKdTtAiHh

